"""Dashboard summaries (REQ-004, UC-03, NB-002).

Pure helpers for the authenticated landing dashboard: no Flask imports, no
request handling. ``app.py`` runs the org-scoped queries and passes the rows
here, so the counting, ordering and serialization can be unit-tested offline.

The dashboard is operational status for the caller's own organization. Money
figures are the organization's own balances (outstanding invoices), never
supplier-wide revenue.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

# An order is "open" until it ships; ready_to_ship still needs a shipment.
OPEN_ORDER_STATUSES = ("pending", "processing", "ready_to_ship")

# Delayed shipments are still in transit — they just need attention.
IN_TRANSIT_STATUSES = ("shipped", "in_transit", "delayed")

# Ticket statuses that still need work. "resolved" is serialized as "closed"
# by the ticket store, so only these two count as open.
OPEN_TICKET_STATUSES = ("open", "in_progress")

# How many rows each recent/attention list shows.
LIST_LIMIT = 5


def _as_datetime(value):
    """A UTC datetime from a datetime or ISO string."""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(str(value)).astimezone(timezone.utc)


def _as_date(value):
    """A date from a date, datetime, or ISO string (tests seed strings)."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return _as_datetime(value).date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _iso_datetime(value):
    timestamp = _as_datetime(value)
    return timestamp.isoformat() if timestamp else None


def _amount(value):
    return Decimal(str(value or 0))


def is_overdue(order, today, terms_days):
    """True when an order is unpaid and past its invoice due date.

    Mirrors ``app.build_outstanding_invoice``: the invoice date is the order's
    creation date and the terms come from the org's validation settings.
    """
    if _amount(order.get("total_amount")) <= _amount(order.get("amount_paid")):
        return False
    invoice_date = _as_date(order.get("created_at"))
    if invoice_date is None:
        return False
    return invoice_date + timedelta(days=terms_days) < today


def _recent_orders(orders, limit):
    # The query returns newest first (created_at desc, order_number desc).
    return [
        {
            "id": str(order["id"]),
            "order_number": order["order_number"],
            "customer_name": order["customer_name"],
            "status": order["status"],
            "total_amount": float(_amount(order.get("total_amount"))),
            "created_at": _iso_datetime(order.get("created_at")),
        }
        for order in orders[:limit]
    ]


def _recent_shipments(shipments, limit):
    data = []
    for shipment in shipments[:limit]:
        delivered = shipment["status"] == "delivered"
        eta = (
            _as_date(shipment.get("delivered_at"))
            if delivered and shipment.get("delivered_at")
            else _as_date(shipment.get("estimated_delivery_date"))
        )
        data.append(
            {
                "id": str(shipment["id"]),
                "tracking_number": shipment.get("tracking_number"),
                "carrier": shipment.get("carrier"),
                "status": shipment["status"],
                "eta": eta.isoformat() if eta else None,
                "delivered": delivered,
            }
        )
    return data


def _low_stock(inventory, limit):
    """Active items whose available stock is at or below the reorder level."""
    rows = [
        item
        for item in inventory
        if int(item.get("quantity_available") or 0)
        <= int(item.get("reorder_level") or 0)
    ]
    # Shortest first — the item furthest below its threshold needs attention.
    rows.sort(
        key=lambda item: (
            int(item.get("quantity_available") or 0)
            - int(item.get("reorder_level") or 0),
            item.get("sku") or "",
        )
    )
    return [
        {
            "id": str(item["id"]),
            "sku": item.get("sku"),
            "name": item.get("name"),
            "quantity_available": int(item.get("quantity_available") or 0),
            "reorder_level": int(item.get("reorder_level") or 0),
        }
        for item in rows[:limit]
    ]


def _open_tickets(tickets, limit):
    data = []
    for ticket in tickets[:limit]:
        reported_on = _as_date(ticket.get("reported_on"))
        data.append(
            {
                "id": str(ticket["id"]),
                "ticket_number": ticket["ticket_number"],
                "title": ticket["title"],
                "priority": ticket["priority"],
                "status": ticket["status"],
                "reported_on": reported_on.isoformat() if reported_on else None,
            }
        )
    return data


def summarize(orders, shipments, inventory, tickets, *, terms_days, today):
    """Build the dashboard payload from the caller's organization's rows.

    ``orders``, ``shipments`` and ``tickets`` arrive newest first from their
    queries; ``inventory`` is the active catalogue.
    """
    counts = {
        "open_orders": sum(
            1 for order in orders if order["status"] in OPEN_ORDER_STATUSES
        ),
        "ready_to_ship": sum(
            1 for shipment in shipments if shipment["status"] == "packed"
        ),
        "in_transit": sum(
            1 for shipment in shipments if shipment["status"] in IN_TRANSIT_STATUSES
        ),
        "delayed_shipments": sum(
            1 for shipment in shipments if shipment["status"] == "delayed"
        ),
        "low_stock": sum(
            1
            for item in inventory
            if int(item.get("quantity_available") or 0)
            <= int(item.get("reorder_level") or 0)
        ),
        "open_tickets": sum(
            1 for ticket in tickets if ticket["status"] in OPEN_TICKET_STATUSES
        ),
        "urgent_open_tickets": sum(
            1
            for ticket in tickets
            if ticket["status"] in OPEN_TICKET_STATUSES
            and ticket["priority"] == "urgent"
        ),
        "overdue_invoices": sum(
            1
            for order in orders
            if is_overdue(order, today, terms_days)
        ),
    }
    return {
        "as_of": today.isoformat(),
        "counts": counts,
        "recent_orders": _recent_orders(orders, LIST_LIMIT),
        "recent_shipments": _recent_shipments(shipments, LIST_LIMIT),
        "low_stock": _low_stock(inventory, LIST_LIMIT),
        "open_tickets": _open_tickets(tickets, LIST_LIMIT),
    }
