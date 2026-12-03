from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable

POST_SHIPMENT_SHIPMENT_STATES = {"shipped", "in_transit", "delivered", "delayed"}


class OrderC4IntegrationError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 409):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _money(val: Any) -> Decimal:
    return Decimal(str(val if val is not None else "0.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

"""
Derive unshipped / partial / full fulfillment dynamically from
sum(shipment_box_items.quantity) vs order_items.quantity (no stored flag).
"""
def derive_line_fulfillment(
    order_items: list[dict[str, Any]],
    shipment_box_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    shipped_totals: dict[Any, int] = {}
    for row in shipment_box_items:
        item_id = row["order_item_id"]
        shipped_totals[item_id] = shipped_totals.get(item_id, 0) + int(row["quantity"])

    result = []
    for item in order_items:
        ordered = int(item["quantity"])
        shipped = shipped_totals.get(item["id"], 0)
        remaining = max(ordered - shipped, 0)
        if shipped == 0:
            state = "unshipped"
        elif shipped < ordered:
            state = "partial"
        else:
            state = "full"
        result.append({
            "order_item_id": item["id"],
            "ordered_quantity": ordered,
            "shipped_quantity": shipped,
            "unshipped_quantity": remaining,
            "fulfillment_state": state,
        })
    return result

"""
Criterion 1 (C3 transaction): Adjust `inventory_items.quantity_committed` by the
exact quantity delta in `shipment_box_items` per `order_item_id`.
- Positive delta: consumes committed reservation (partial shipment leaves balance committed).
- Negative delta (box item reduced/removed): restores committed reservation up to order_item quantity.
"""

def sync_reservations_on_box_change(
    *,
    order_items_by_id: dict[Any, dict[str, Any]],
    inventory_by_id: dict[Any, dict[str, Any]],
    new_box_items: list[dict[str, Any]],
    prior_box_items: list[dict[str, Any]] | None = None,
) -> dict[Any, int]:

    prior_qty: dict[Any, int] = {}
    for row in (prior_box_items or []):
        iid = row["order_item_id"]
        prior_qty[iid] = prior_qty.get(iid, 0) + int(row["quantity"])

    next_qty: dict[Any, int] = {}
    for row in new_box_items:
        iid = row["order_item_id"]
        next_qty[iid] = next_qty.get(iid, 0) + int(row["quantity"])

    all_item_ids = set(prior_qty.keys()) | set(next_qty.keys())
    deltas_by_inventory: dict[Any, int] = {}

    for item_id in all_item_ids:
        if item_id not in order_items_by_id:
            raise OrderC4IntegrationError("INVALID_ORDER_ITEM", f"Unknown order_item_id: {item_id}", 422)

        order_item = order_items_by_id[item_id]
        ordered_qty = int(order_item["quantity"])
        target_shipped = next_qty.get(item_id, 0)
        if target_shipped < 0 or target_shipped > ordered_qty:
            raise OrderC4IntegrationError(
                "INVALID_SHIPPED_QUANTITY",
                f"Shipped quantity {target_shipped} must be between 0 and ordered {ordered_qty}.",
                422,
            )

        delta = target_shipped - prior_qty.get(item_id, 0)
        if delta == 0:
            continue

        inv_id = order_item["inventory_item_id"]
        inv = inventory_by_id[inv_id]
        committed = int(inv.get("quantity_committed", 0))

        if delta > 0:
            # Consume reservation for shipped quantity
            if committed < delta:
                raise OrderC4IntegrationError(
                    "INSUFFICIENT_COMMITTED_STOCK",
                    f"Committed quantity ({committed}) < shipped increase ({delta}).",
                    409,
                )
            inv["quantity_committed"] = committed - delta
        else:
            # Restore unshipped quantity back to committed reservation (capped at ordered_qty)
            restored = abs(delta)
            inv["quantity_committed"] = committed + restored

        deltas_by_inventory[inv_id] = deltas_by_inventory.get(inv_id, 0) + delta

    return deltas_by_inventory

"""
Sum `shipments.shipping_cost` (or fallback sum of `shipment_boxes.shipping_cost`
if only box costs are present on a shipment dict). Client costs are never used.
"""
def sum_incurred_shipping(shipments: list[dict[str, Any]]) -> Decimal:

    total = Decimal("0.00")
    for s in shipments:
        if s.get("shipping_cost") is not None:
            total += _money(s["shipping_cost"])
        else:
            box_sum = sum((_money(b.get("shipping_cost")) for b in s.get("boxes", [])), Decimal("0.00"))
            total += box_sum
    return _money(total)

"""
ORD-014 + DEC-007 interim rule:
    -Never trust client-supplied shipping_cost or total_amount.
    -When an order with shipped activity is modified or cancelled, bill incurred
    shipping charges from C4's rate-derived `shipments.shipping_cost`.
    -Represent partial charge/refund explicitly via `shipping_adjustment_amount`
    (incurred_shipping - previously_billed_shipping): positive = charge due,
    negative = refund/credit due.
"""
def apply_ord_014_post_shipment_billing(
    order: dict[str, Any],
    shipments: list[dict[str, Any]],
    *,
    action: str,  # "modify" | "cancel"
    ignore_client_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:

    _ = ignore_client_payload

    incurred = sum_incurred_shipping(shipments)
    previously_billed = _money(order.get("billed_shipping_amount"))
    has_shipped = order.get("status") in {"shipped", "partially_shipped", "paid"} or any(
        s.get("status") in POST_SHIPMENT_SHIPMENT_STATES or _money(s.get("shipping_cost")) > Decimal("0.00")
        for s in shipments
    )

    if has_shipped:
        adjustment = _money(incurred - previously_billed)
        order["incurred_shipping_cost"] = str(incurred)
        order["billed_shipping_amount"] = str(incurred)
        order["shipping_adjustment_amount"] = str(adjustment)
        order["shipping_cost"] = str(incurred)

        if action == "cancel":
            order["status"] = "cancelled"
            order["total_amount"] = str(incurred)
        elif action == "modify":
            subtotal = _money(order.get("subtotal_amount"))
            order["total_amount"] = str(_money(subtotal + incurred))
        else:
            raise OrderC4IntegrationError("INVALID_ACTION", f"Unsupported action: {action}", 400)
    else:
        order["incurred_shipping_cost"] = "0.00"
        order["shipping_adjustment_amount"] = str(_money(Decimal("0.00") - previously_billed))
        order["billed_shipping_amount"] = "0.00"
        if action == "cancel":
            order["status"] = "cancelled"
            order["shipping_cost"] = "0.00"
            order["total_amount"] = "0.00"

    return order

"""
ORD-015: Record order payment date and set `shipments.payment_received_at` on
all shipments for the order so C4's 30-day retention trigger can age them out.
"""
def sync_payment_date_to_shipments(
    order: dict[str, Any],
    shipments: list[dict[str, Any]],
    payment_date: Any,
) -> dict[str, Any]:

    if isinstance(payment_date, datetime):
        dt = payment_date if payment_date.tzinfo else payment_date.replace(tzinfo=timezone.utc)
    else:
        raw = str(payment_date).strip()
        dt = datetime.fromisoformat(raw) if "T" in raw else datetime.combine(
            datetime.fromisoformat(raw[:10]).date(), datetime.min.time(), tzinfo=timezone.utc
        )

    order["payment_date"] = dt.date().isoformat()
    for shipment in shipments:
        shipment["payment_received_at"] = dt.isoformat()

    return order

"""
Handle C4's BEFORE DELETE retention guard (`SQLSTATE ICE01` -> HTTP 409)
during order teardown rather than assuming cascade deletion always succeeds.
"""
def teardown_order_respecting_retention(delete_order_fn: Callable[[Any], None], order_id: Any) -> dict[str, Any]:

    try:
        delete_order_fn(order_id)
        return {"ok": True, "order_id": order_id, "deleted": True}
    except Exception as exc:
        sqlstate = getattr(exc, "pgcode", None) or getattr(getattr(exc, "orig", None), "pgcode", None)
        if sqlstate == "ICE01" or "ICE01" in str(exc):
            raise OrderC4IntegrationError(
                "SHIPMENT_RETENTION_HOLD",
                "Order cannot be deleted while C4 retention guard holds an active/retained shipment (ICE01).",
                409,
            ) from exc
        raise

"""
Keep GET /api/orders compatible with C4's shipment form (`data[].order_items[]` with
id, quantity, unit_price, inventory name; customer name/number/status), sum
`shipments.shipping_cost` into order totals, and expose frozen `shipments.destination_*`
without mutating customer addresses (GEN-030).
"""
def build_orders_response_for_shipments(
    orders: list[dict[str, Any]],
    customers_by_id: dict[Any, dict[str, Any]],
    order_items_by_order: dict[Any, list[dict[str, Any]]],
    inventory_by_id: dict[Any, dict[str, Any]],
    shipments_by_order: dict[Any, list[dict[str, Any]]] | None = None,
) -> list[dict[str, Any]]:

    shipments_by_order = shipments_by_order or {}
    items_out = []

    for order in orders:
        cust = customers_by_id.get(order["customer_id"], {})
        order_shipments = shipments_by_order.get(order["id"], [])
        incurred_ship = sum_incurred_shipping(order_shipments)
        subtotal = _money(order.get("subtotal_amount"))
        shipping_used = incurred_ship if order_shipments else _money(order.get("shipping_cost"))
        total_with_shipping = _money(subtotal + shipping_used)

        formatted_order_items = []
        for raw_item in order_items_by_order.get(order["id"], []):
            inv = inventory_by_id.get(raw_item["inventory_item_id"], {})
            formatted_order_items.append({
                "id": raw_item["id"],
                "quantity": int(raw_item["quantity"]),
                "unit_price": str(_money(raw_item["unit_price"])),
                "inventory": {
                    "id": inv.get("id", raw_item["inventory_item_id"]),
                    "name": inv.get("name", ""),
                },
            })

        frozen_destinations = [
            {
                "shipment_id": s.get("id"),
                "status": s.get("status"),
                "destination_name": s.get("destination_name"),
                "destination_line1": s.get("destination_line1"),
                "destination_city": s.get("destination_city"),
                "destination_postal_code": s.get("destination_postal_code"),
                "destination_country": s.get("destination_country"),
            }
            for s in order_shipments
        ]

        items_out.append({
            "id": order["id"],
            "status": order.get("status", "reserved"),
            "subtotal_amount": str(subtotal),
            "shipping_cost": str(shipping_used),
            "total_amount": str(total_with_shipping),
            "payment_date": order.get("payment_date"),
            "customer": {
                "id": cust.get("id"),
                "name": cust.get("name", ""),
                "number": cust.get("number", ""),
                "status": cust.get("status", ""),
            },
            "order_items": formatted_order_items,
            "shipment_destinations": frozen_destinations,
        })

    return items_out