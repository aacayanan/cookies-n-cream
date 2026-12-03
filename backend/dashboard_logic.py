"""Dashboard summaries (REQ-004, UC-03, NB-002).

Pure helpers for the authenticated landing dashboard: no Flask imports, no
request handling. ``app.py`` runs the org-scoped queries and passes the rows
here, so the counting, ordering and serialization can be unit-tested offline.

The dashboard is operational status for the caller's own organization. Money
figures are the organization's own balances (outstanding invoices and payment
revenue), never supplier-wide totals.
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

# The dashboard trend chart windows, keyed by the `?range=` values the
# frontend sends. The default matches the chart's "Last 30 days" selection.
TREND_RANGES = {"7d": 7, "30d": 30, "90d": 90}
DEFAULT_TREND_DAYS = 30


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


def _utc_day(value):
    """The UTC calendar date of a date, datetime, or ISO timestamp string."""
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return _as_datetime(value).date()
    except (TypeError, ValueError):
        return _as_date(value)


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


def _payment_status(order):
    """How far an order is toward its total: paid, partial, unpaid or none."""
    total = _amount(order.get("total_amount"))
    paid = _amount(order.get("amount_paid"))
    if total <= 0:
        return "none"  # nothing was billed, so there is nothing to settle
    if paid >= total:
        return "paid"
    if paid > 0:
        return "partial"
    return "unpaid"


def _recent_orders(orders, limit):
    # The query returns newest first (created_at desc, order_number desc).
    data = []
    for order in orders[:limit]:
        expected_ship_date = _as_date(order.get("expected_ship_date"))
        data.append(
            {
                "id": str(order["id"]),
                "order_number": order["order_number"],
                "customer_name": order["customer_name"],
                "status": order["status"],
                "total_amount": float(_amount(order.get("total_amount"))),
                "amount_paid": float(_amount(order.get("amount_paid"))),
                "payment_status": _payment_status(order),
                "item_quantity": int(order.get("item_quantity") or 0),
                "expected_ship_date": (
                    expected_ship_date.isoformat() if expected_ship_date else None
                ),
                "created_at": _iso_datetime(order.get("created_at")),
            }
        )
    return data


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


def _window_totals(orders, payments, start, end):
    """Orders placed and payments received inside ``[start, end]``."""
    order_count = 0
    for order in orders:
        created = _utc_day(order.get("created_at"))
        if created is not None and start <= created <= end:
            order_count += 1
    revenue = Decimal(0)
    for payment in payments:
        received = _utc_day(payment.get("received_on"))
        if received is not None and start <= received <= end:
            revenue += _amount(payment.get("amount"))
    return {"orders": order_count, "revenue": float(revenue)}


def build_trend(orders, payments, *, days, today):
    """Daily order counts and payment revenue for the chart (NB-002).

    Days are UTC calendar dates, matching the daily ticket report. Revenue is
    money actually received (``order_payments``), not the billed order total.
    Every day in the window is present, zero-filled, so the chart has no gaps;
    ``previous`` covers the equally long window just before it, so the UI's
    period-over-period change is computed from real dates.
    """
    start = today - timedelta(days=days - 1)
    points = []
    day = start
    while day <= today:
        points.append({"date": day.isoformat(), "orders": 0, "revenue": 0.0})
        day += timedelta(days=1)

    by_date = {point["date"]: point for point in points}
    for order in orders:
        created = _utc_day(order.get("created_at"))
        point = by_date.get(created.isoformat()) if created else None
        if point is not None:
            point["orders"] += 1

    revenue = {}
    for payment in payments:
        received = _utc_day(payment.get("received_on"))
        if received is not None and received.isoformat() in by_date:
            key = received.isoformat()
            revenue[key] = revenue.get(key, Decimal(0)) + _amount(
                payment.get("amount")
            )
    for key, amount in revenue.items():
        by_date[key]["revenue"] = float(amount)

    previous_end = start - timedelta(days=1)
    previous_start = start - timedelta(days=days)
    return {
        "days": days,
        "start": start.isoformat(),
        "end": today.isoformat(),
        "points": points,
        "totals": _window_totals(orders, payments, start, today),
        "previous": _window_totals(orders, payments, previous_start, previous_end),
    }


def summarize(
    orders,
    shipments,
    inventory,
    tickets,
    *,
    terms_days,
    today,
    payments=(),
    trend_days=None,
):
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
    data = {
        "as_of": today.isoformat(),
        "counts": counts,
        "recent_orders": _recent_orders(orders, LIST_LIMIT),
        "recent_shipments": _recent_shipments(shipments, LIST_LIMIT),
        "low_stock": _low_stock(inventory, LIST_LIMIT),
        "open_tickets": _open_tickets(tickets, LIST_LIMIT),
    }
    if trend_days is not None:
        data["trend"] = build_trend(
            orders, payments, days=trend_days, today=today
        )
    return data
