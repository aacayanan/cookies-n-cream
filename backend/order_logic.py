"""Order-entry rules (C3) and the C4 integration helpers.

Pure functions only: no Flask, no database, no auth. `backend/app.py` calls
these from its routes; the offline suite tests them directly. The helpers that
touch the database do so through the caller's transaction — they compute the
values and deltas, the route executes the SQL.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable

# Order-total limits by customer status (ORD-012). The total includes shipping
# (ORD-006). None means no status-based limit.
ORDER_LIMITS = {
    "ok": Decimal("3000.00"),
    "shaky": Decimal("500.00"),
    "preferred": None,
}

# Shipment states that mean goods have left the warehouse (ORD-014).
POST_SHIPMENT_SHIPMENT_STATES = {"shipped", "in_transit", "delivered", "delayed"}

# Display-only order states. The stored enum is the baseline's
# pending/processing/ready_to_ship/shipped/delivered/cancelled; partial
# fulfillment is derived, never stored (DEC-021).
ORDER_STATUSES = (
    "pending",
    "processing",
    "ready_to_ship",
    "shipped",
    "delivered",
    "cancelled",
)


class OrderC4IntegrationError(Exception):
    """A business-rule failure the route turns into a JSON error response."""

    def __init__(self, code: str, message: str, status_code: int = 409):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _money(val: Any) -> Decimal:
    return Decimal(str(val if val is not None else "0.00")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def _jsonable(value: Any) -> Any:
    """Dates/UUIDs become strings; everything else is passed through."""
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def compute_order_totals(lines: list[dict[str, Any]]) -> Decimal:
    """Sum the line totals, rounded half-up (ORD-006).

    Each line carries `quantity` and `unit_price`. The price is the server-side
    inventory price; a client-supplied total or line cost is never used.
    """
    subtotal = Decimal("0.00")
    for line in lines:
        subtotal += _money(line["unit_price"]) * int(line["quantity"])
    return _money(subtotal)


def check_order_limit(
    customer_status: str,
    total: Any,
    limits: dict[str, Decimal | None] | None = None,
) -> tuple[bool, Decimal | None]:
    """True when `total` is within the customer status's limit (ORD-012).

    Returns (ok, limit); `limit` is None for a preferred customer. An unknown
    status is treated as the neutral `ok` limit so a bad value cannot silently
    grant unlimited order value. `limits` is the organization's limits from
    the C6 validation settings (GEN-011); ORDER_LIMITS when not given.
    """
    limits = ORDER_LIMITS if limits is None else limits
    limit = limits.get(customer_status, limits["ok"])
    if limit is None:
        return True, None
    return _money(total) <= limit, limit


def derive_line_fulfillment(
    order_items: list[dict[str, Any]],
    shipment_box_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Derive unshipped / partial / full fulfillment per order line.

    The state is computed from sum(shipment_box_items.quantity) against
    order_items.quantity — there is no stored flag to go stale (DEC-021).
    """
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
        result.append(
            {
                "order_item_id": item["id"],
                "ordered_quantity": ordered,
                "shipped_quantity": shipped,
                "unshipped_quantity": remaining,
                "fulfillment_state": state,
            }
        )
    return result


def derive_order_status(
    stored_status: str,
    order_items: list[dict[str, Any]],
    shipment_box_items: list[dict[str, Any]],
    all_shipments_delivered: bool = False,
) -> str:
    """The status to display, derived from what has actually shipped.

    `cancelled` and `delivered` are terminal. Otherwise the stored workflow
    status is overlaid with the shipment-derived state: nothing shipped keeps
    the stored status, a partial shipment reads `partially_shipped`, and a full
    shipment reads `shipped` (or `delivered` once every shipment is delivered).
    """
    if stored_status in {"cancelled", "delivered"}:
        return stored_status

    ordered = sum(int(item["quantity"]) for item in order_items)
    shipped = sum(int(row["quantity"]) for row in shipment_box_items)

    if ordered > 0 and shipped >= ordered:
        return "delivered" if all_shipments_delivered else "shipped"
    if shipped > 0:
        return "partially_shipped"
    return stored_status


def plan_reservations(
    lines: list[dict[str, Any]],
    inventory_by_id: dict[Any, dict[str, Any]],
    expected_dates_by_item: dict[Any, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Plan a reservation for each order line (ORD-008/009/010).

    Returns (reservations, shortages). A shortage carries the available
    quantity and the expected replenishment date (`min(expected_date)` over the
    item's planned receipts), so the route can answer ORD-009 honestly. No
    backorders: a line that does not fit is a shortage, not a partial
    reservation (DEC-008 is still open).
    """
    expected_dates_by_item = expected_dates_by_item or {}
    reservations: list[dict[str, Any]] = []
    shortages: list[dict[str, Any]] = []

    for line in lines:
        item_id = line["inventory_item_id"]
        requested = int(line["quantity"])
        inv = inventory_by_id.get(item_id, {})
        on_hand = int(inv.get("quantity_on_hand", 0))
        committed = int(inv.get("quantity_committed", 0))
        available = int(inv.get("quantity_available", on_hand - committed))

        if requested > available:
            shortages.append(
                {
                    "inventory_item_id": item_id,
                    "requested_quantity": requested,
                    "available_quantity": available,
                    "expected_date": expected_dates_by_item.get(item_id),
                }
            )
        else:
            reservations.append(
                {
                    "inventory_item_id": item_id,
                    "quantity": requested,
                }
            )

    return reservations, shortages


def sync_reservations_on_box_change(
    *,
    order_items_by_id: dict[Any, dict[str, Any]],
    inventory_by_id: dict[Any, dict[str, Any]],
    new_box_items: list[dict[str, Any]],
    prior_box_items: list[dict[str, Any]] | None = None,
) -> dict[Any, int]:
    """Adjust `quantity_committed` by the shipped delta per order line.

    A positive delta consumes the committed reservation for the shipped
    quantity; the unshipped balance stays committed. A negative delta (a box is
    reduced or removed) restores the reservation, capped at the item's
    on-hand quantity so the `committed <= on_hand` constraint cannot be
    violated. Returns {inventory_item_id: delta}; the caller applies it in its
    own transaction.
    """
    prior_qty: dict[Any, int] = {}
    for row in (prior_box_items or []):
        item_id = row["order_item_id"]
        prior_qty[item_id] = prior_qty.get(item_id, 0) + int(row["quantity"])

    next_qty: dict[Any, int] = {}
    for row in new_box_items:
        item_id = row["order_item_id"]
        next_qty[item_id] = next_qty.get(item_id, 0) + int(row["quantity"])

    all_item_ids = set(prior_qty.keys()) | set(next_qty.keys())
    deltas_by_inventory: dict[Any, int] = {}

    for item_id in all_item_ids:
        if item_id not in order_items_by_id:
            raise OrderC4IntegrationError(
                "INVALID_ORDER_ITEM", f"Unknown order_item_id: {item_id}", 422
            )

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

        inv_id = str(order_item["inventory_item_id"])
        inv = inventory_by_id.get(inv_id)
        if inv is None:
            raise OrderC4IntegrationError(
                "UNKNOWN_INVENTORY_ITEM",
                f"No inventory row for order_item_id: {item_id}",
                422,
            )
        committed = int(inv.get("quantity_committed", 0))

        if delta > 0:
            if committed < delta:
                raise OrderC4IntegrationError(
                    "INSUFFICIENT_COMMITTED_STOCK",
                    f"Committed quantity ({committed}) < shipped increase ({delta}).",
                    409,
                )
            inv["quantity_committed"] = committed - delta
        else:
            on_hand = int(inv.get("quantity_on_hand", committed + abs(delta)))
            inv["quantity_committed"] = min(committed + abs(delta), on_hand)

        deltas_by_inventory[inv_id] = deltas_by_inventory.get(inv_id, 0) + delta

    return deltas_by_inventory


def sum_incurred_shipping(shipments: list[dict[str, Any]]) -> Decimal:
    """Sum `shipments.shipping_cost`, falling back to the boxes' costs.

    A client-supplied shipping cost is never used (DEC-021).
    """
    total = Decimal("0.00")
    for shipment in shipments:
        if shipment.get("shipping_cost") is not None:
            total += _money(shipment["shipping_cost"])
        else:
            total += sum(
                (_money(box.get("shipping_cost")) for box in shipment.get("boxes", [])),
                Decimal("0.00"),
            )
    return _money(total)


def apply_ord_014_post_shipment_billing(
    order: dict[str, Any],
    shipments: list[dict[str, Any]],
    *,
    action: str,
    ignore_client_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Bill incurred shipping when a shipped order is modified or cancelled.

    ORD-014 + DEC-007 interim rule:
    - never trust a client-supplied shipping_cost or total_amount;
    - when the order has shipped activity, bill the rate-derived
      `shipments.shipping_cost`;
    - represent the partial charge/refund explicitly as
      `shipping_adjustment_amount` (incurred - previously billed): positive =
      charge due, negative = refund/credit due.
    """
    _ = ignore_client_payload

    if action not in {"modify", "cancel"}:
        raise OrderC4IntegrationError(
            "INVALID_ACTION", f"Unsupported action: {action}", 400
        )

    incurred = sum_incurred_shipping(shipments)
    previously_billed = _money(order.get("billed_shipping_amount"))
    # "Has shipped" is a fact about the shipments, not about a status string.
    # The old check treated "paid" as proof of shipment; payment is not
    # shipment, and `partially_shipped`/`paid` are not stored enum values.
    has_shipped = (
        order.get("status") == "shipped"
        or int(order.get("shipped_quantity", 0) or 0) > 0
        or any(
            shipment.get("status") in POST_SHIPMENT_SHIPMENT_STATES
            or _money(shipment.get("shipping_cost")) > Decimal("0.00")
            or int(shipment.get("shipped_quantity", 0) or 0) > 0
            for shipment in shipments
        )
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
        else:
            subtotal = _money(order.get("subtotal_amount"))
            order["total_amount"] = str(_money(subtotal + incurred))
    else:
        order["incurred_shipping_cost"] = "0.00"
        order["shipping_adjustment_amount"] = str(
            _money(Decimal("0.00") - previously_billed)
        )
        order["billed_shipping_amount"] = "0.00"
        order["shipping_cost"] = "0.00"
        order["total_amount"] = str(_money(order.get("subtotal_amount")))
        if action == "cancel":
            order["status"] = "cancelled"
            order["total_amount"] = "0.00"

    return order


def sync_payment_date_to_shipments(
    order: dict[str, Any],
    shipments: list[dict[str, Any]],
    payment_date: Any,
) -> dict[str, Any]:
    """Record an order payment date and set `shipments.payment_received_at`.

    ORD-015: C4's 30-day retention trigger uses `payment_received_at` as one of
    its two milestones, so a recorded payment must reach the shipments.
    """
    if isinstance(payment_date, datetime):
        dt = payment_date if payment_date.tzinfo else payment_date.replace(
            tzinfo=timezone.utc
        )
    else:
        raw = str(payment_date).strip()
        dt = (
            datetime.fromisoformat(raw)
            if "T" in raw
            else datetime.combine(
                datetime.fromisoformat(raw[:10]).date(),
                datetime.min.time(),
                tzinfo=timezone.utc,
            )
        )

    order["payment_date"] = dt.date().isoformat()
    for shipment in shipments:
        shipment["payment_received_at"] = dt.isoformat()

    return order


def teardown_order_respecting_retention(
    delete_order_fn: Callable[[Any], None], order_id: Any
) -> dict[str, Any]:
    """Run an order delete and map C4's retention refusal (ICE01) to 409.

    The BEFORE DELETE trigger on shipments also fires on the order cascade, so
    a teardown must handle the refusal rather than assume the delete succeeds.
    """
    try:
        delete_order_fn(order_id)
        return {"ok": True, "order_id": order_id, "deleted": True}
    except Exception as exc:
        sqlstate = getattr(exc, "pgcode", None) or getattr(
            getattr(exc, "orig", None), "pgcode", None
        )
        if sqlstate == "ICE01" or "ICE01" in str(exc):
            raise OrderC4IntegrationError(
                "SHIPMENT_RETENTION_HOLD",
                "Order cannot be deleted while C4 retention guard holds an "
                "active/retained shipment (ICE01).",
                409,
            ) from exc
        raise


def build_orders_response_for_shipments(
    orders: list[dict[str, Any]],
    customers_by_id: dict[Any, dict[str, Any]],
    order_items_by_order: dict[Any, list[dict[str, Any]]],
    inventory_by_id: dict[Any, dict[str, Any]],
    shipments_by_order: dict[Any, list[dict[str, Any]]] | None = None,
    box_items_by_order: dict[Any, list[dict[str, Any]]] | None = None,
    payments_by_order: dict[Any, list[dict[str, Any]]] | None = None,
) -> list[dict[str, Any]]:
    """Build the `GET /api/orders` response.

    Keeps the `items[]` shape the C4 shipment form reads
    (`id, inventory_item_id, name, sku, quantity, unit_price`) and adds the C3
    fields: rich `order_items`, customer name/number/status, dates, shipping
    type, server-computed totals, payment dates and derived fulfillment.
    Totals include `shipments.shipping_cost` rather than a client value.
    """
    shipments_by_order = shipments_by_order or {}
    box_items_by_order = box_items_by_order or {}
    payments_by_order = payments_by_order or {}
    out = []

    for order in orders:
        customer = customers_by_id.get(str(order["customer_id"]), {})
        order_shipments = shipments_by_order.get(str(order["id"]), [])
        box_items = box_items_by_order.get(str(order["id"]), [])
        incurred_shipping = sum_incurred_shipping(order_shipments)
        subtotal = _money(order.get("subtotal_amount"))
        if order.get("status") == "cancelled":
            # A cancelled order's stored total is what ORD-014 billed (the
            # incurred shipping), not a fresh subtotal + shipping sum.
            shipping_used = _money(order.get("shipping_cost"))
            total = _money(order.get("total_amount"))
        else:
            shipping_used = (
                incurred_shipping
                if order_shipments
                else _money(order.get("shipping_cost"))
            )
            total = _money(subtotal + shipping_used)

        raw_items = order_items_by_order.get(str(order["id"]), [])
        fulfillment = {
            row["order_item_id"]: row
            for row in derive_line_fulfillment(raw_items, box_items)
        }

        items = []
        rich_items = []
        for raw_item in raw_items:
            inv = inventory_by_id.get(str(raw_item["inventory_item_id"]), {})
            item_id = raw_item["id"]
            line = fulfillment.get(item_id, {})
            unit_price = _money(raw_item["unit_price"])
            items.append(
                {
                    "id": _jsonable(item_id),
                    "inventory_item_id": _jsonable(raw_item["inventory_item_id"]),
                    "name": inv.get("name", ""),
                    "sku": inv.get("sku", ""),
                    "quantity": int(raw_item["quantity"]),
                    "unit_price": float(unit_price),
                }
            )
            rich_items.append(
                {
                    "id": _jsonable(item_id),
                    "inventory_item_id": _jsonable(raw_item["inventory_item_id"]),
                    "inventory": {
                        "id": _jsonable(
                            inv.get("id", raw_item["inventory_item_id"])
                        ),
                        "name": inv.get("name", ""),
                        "sku": inv.get("sku", ""),
                        "flavor_name": inv.get("flavor_name"),
                        "container_size_name": inv.get("container_size_name"),
                    },
                    "quantity": int(raw_item["quantity"]),
                    "unit_price": str(unit_price),
                    "line_total": str(_money(unit_price * int(raw_item["quantity"]))),
                    "shipped_quantity": line.get("shipped_quantity", 0),
                    "unshipped_quantity": line.get(
                        "unshipped_quantity", int(raw_item["quantity"])
                    ),
                    "fulfillment_state": line.get("fulfillment_state", "unshipped"),
                }
            )

        destinations = [
            {
                "shipment_id": _jsonable(shipment.get("id")),
                "status": shipment.get("status"),
                "destination_name": shipment.get("destination_name"),
                "destination_address_line_1": shipment.get(
                    "destination_address_line_1"
                ),
                "destination_city": shipment.get("destination_city"),
                "destination_state": shipment.get("destination_state"),
                "destination_postal_code": shipment.get("destination_postal_code"),
            }
            for shipment in order_shipments
        ]

        out.append(
            {
                "id": str(order["id"]),
                "order_number": order.get("order_number"),
                "status": derive_order_status(
                    order.get("status", "processing"), raw_items, box_items
                ),
                "stored_status": order.get("status", "processing"),
                "requested_shipping_type": order.get("requested_shipping_type"),
                "requested_receipt_date": _jsonable(
                    order.get("requested_receipt_date")
                ),
                "expected_ship_date": _jsonable(order.get("expected_ship_date")),
                "subtotal_amount": str(subtotal),
                "shipping_cost": str(shipping_used),
                "billed_shipping_amount": str(
                    _money(order.get("billed_shipping_amount"))
                ),
                "total_amount": str(total),
                "payment_received_at": _jsonable(order.get("payment_received_at")),
                "payment_dates": [
                    _jsonable(payment.get("received_on"))
                    for payment in payments_by_order.get(str(order["id"]), [])
                ],
                # C4's shipment form reads the flat customer fields.
                "customer_id": str(order["customer_id"]),
                "customer_name": customer.get("name", ""),
                "customer": {
                    "id": _jsonable(customer.get("id")),
                    "name": customer.get("name", ""),
                    "number": customer.get("number", ""),
                    "status": customer.get("status", ""),
                },
                # The C4 shipment form reads `items`; C3 adds `order_items`.
                "items": items,
                "order_items": rich_items,
                "shipment_destinations": destinations,
            }
        )

    return out
