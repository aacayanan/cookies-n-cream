"""Tests for the dashboard endpoint and its pure summary (REQ-004, NB-002).

Covers the counts (open orders, packed / in-transit / delayed shipments, low
stock, open and urgent tickets, overdue invoices), the recent/attention lists,
the trend chart's daily order/revenue buckets and range windows, org scoping,
auth, the empty state and the database-unreachable 503 path.
"""

from datetime import date, datetime, timezone

import psycopg
import pytest

import dashboard_logic

URL = "/api/dashboard"


def order(**overrides):
    row = {
        "id": "o-1",
        "order_number": 1042,
        "status": "pending",
        "total_amount": "412.50",
        "created_at": "2026-12-10T10:00:00+00:00",
        "customer_name": "ACME Distribution",
        "amount_paid": "0",
    }
    row.update(overrides)
    return row


def shipment(**overrides):
    row = {
        "id": "s-1",
        "tracking_number": "TRK-8842193",
        "carrier": "FrostLine Freight",
        "status": "packed",
        "estimated_delivery_date": "2026-12-14",
        "delivered_at": None,
        "created_at": "2026-12-10T10:00:00+00:00",
    }
    row.update(overrides)
    return row


def inventory_item(**overrides):
    row = {
        "id": "i-1",
        "sku": "DRI-BLK-10",
        "name": "Dry Ice Blocks 10lb",
        "quantity_available": 5,
        "reorder_level": 20,
    }
    row.update(overrides)
    return row


def ticket(**overrides):
    row = {
        "id": "t-1",
        "ticket_number": 104,
        "title": "Melted product on arrival",
        "priority": "urgent",
        "status": "open",
        "reported_on": "2026-12-09",
    }
    row.update(overrides)
    return row


def payment(**overrides):
    row = {"id": "p-1", "received_on": "2026-12-10", "amount": "100.00"}
    row.update(overrides)
    return row


TODAY = date(2026, 12, 11)


# --- The pure summary ---------------------------------------------------------


def test_summarize_counts_each_operational_status():
    data = dashboard_logic.summarize(
        [
            order(id="o1", status="pending"),
            order(id="o2", status="ready_to_ship"),
            order(id="o3", status="shipped"),
            order(id="o4", status="cancelled"),
        ],
        [
            shipment(id="s1", status="packed"),
            shipment(id="s2", status="in_transit"),
            shipment(id="s3", status="delayed"),
            shipment(id="s4", status="delivered", delivered_at="2026-12-09"),
        ],
        [
            inventory_item(id="i1", quantity_available=5, reorder_level=20),
            inventory_item(id="i2", quantity_available=50, reorder_level=50),
            inventory_item(id="i3", quantity_available=100, reorder_level=20),
        ],
        [
            ticket(id="t1", status="open", priority="urgent"),
            ticket(id="t2", status="in_progress", priority="high"),
            ticket(id="t3", status="closed", priority="urgent"),
        ],
        terms_days=30,
        today=TODAY,
    )

    assert data["counts"] == {
        "open_orders": 2,
        "ready_to_ship": 1,
        "in_transit": 2,
        "delayed_shipments": 1,
        "low_stock": 2,
        "open_tickets": 2,
        "urgent_open_tickets": 1,
        "overdue_invoices": 0,
    }
    assert data["as_of"] == "2026-12-11"


def test_overdue_counts_only_unpaid_orders_past_terms():
    data = dashboard_logic.summarize(
        [
            # Due 2026-10-31 — unpaid and past due.
            order(id="o1", created_at="2026-10-01T10:00:00+00:00"),
            # Same date but fully paid.
            order(
                id="o2",
                created_at="2026-10-01T10:00:00+00:00",
                amount_paid="412.50",
            ),
            # Recent enough to be inside the 30-day terms.
            order(id="o3", created_at="2026-12-05T10:00:00+00:00"),
            # Part-paid but still past due.
            order(
                id="o4",
                created_at="2026-10-01T10:00:00+00:00",
                amount_paid="100.00",
            ),
        ],
        [],
        [],
        [],
        terms_days=30,
        today=TODAY,
    )

    assert data["counts"]["overdue_invoices"] == 2


def test_low_stock_is_sorted_shortest_first_and_limited():
    data = dashboard_logic.summarize(
        [],
        [],
        [
            inventory_item(id="i1", sku="B", quantity_available=10, reorder_level=10),
            inventory_item(id="i2", sku="A", quantity_available=1, reorder_level=10),
            inventory_item(id="i3", sku="C", quantity_available=20, reorder_level=20),
            inventory_item(id="i4", sku="D", quantity_available=50, reorder_level=10),
            inventory_item(id="i5", sku="E", quantity_available=9, reorder_level=10),
            inventory_item(id="i6", sku="F", quantity_available=0, reorder_level=10),
            inventory_item(id="i7", sku="G", quantity_available=2, reorder_level=10),
        ],
        [],
        terms_days=30,
        today=TODAY,
    )

    assert data["counts"]["low_stock"] == 6
    # Most units short first; ties break by SKU; only five rows are shown.
    assert [item["id"] for item in data["low_stock"]] == [
        "i6",  # 0 - 10
        "i2",  # 1 - 10
        "i7",  # 2 - 10
        "i5",  # 9 - 10
        "i1",  # 10 - 10, SKU B
    ]


def test_recent_lists_keep_query_order_and_serialize_fields():
    data = dashboard_logic.summarize(
        [order(id="o1", created_at="2026-12-10T10:00:00+00:00")],
        [
            shipment(
                id="s1",
                status="delivered",
                delivered_at="2026-12-09T08:00:00+00:00",
                estimated_delivery_date="2026-12-08",
            )
        ],
        [inventory_item()],
        [ticket()],
        terms_days=30,
        today=TODAY,
    )

    assert data["recent_orders"] == [
        {
            "id": "o1",
            "order_number": 1042,
            "customer_name": "ACME Distribution",
            "status": "pending",
            "total_amount": 412.5,
            "amount_paid": 0.0,
            "payment_status": "unpaid",
            "item_quantity": 0,
            "expected_ship_date": None,
            "created_at": "2026-12-10T10:00:00+00:00",
        }
    ]
    # A delivered shipment shows the delivery date, not the estimate.
    assert data["recent_shipments"][0]["eta"] == "2026-12-09"
    assert data["recent_shipments"][0]["delivered"] is True
    assert data["open_tickets"][0]["reported_on"] == "2026-12-09"
    assert data["low_stock"][0]["quantity_available"] == 5


def test_recent_orders_carry_quantity_payment_and_ship_date():
    data = dashboard_logic.summarize(
        [
            order(
                id="paid",
                item_quantity=7,
                amount_paid="412.50",
                expected_ship_date="2026-12-15",
            ),
            order(id="partial", total_amount="100.00", amount_paid="40.00"),
            order(id="unpaid", total_amount="100.00", amount_paid="0"),
            order(id="free", total_amount="0", amount_paid="0"),
        ],
        [],
        [],
        [],
        terms_days=30,
        today=TODAY,
    )

    rows = {row["id"]: row for row in data["recent_orders"]}
    assert rows["paid"]["item_quantity"] == 7
    assert rows["paid"]["amount_paid"] == 412.5
    assert rows["paid"]["payment_status"] == "paid"
    assert rows["paid"]["expected_ship_date"] == "2026-12-15"
    assert rows["partial"]["payment_status"] == "partial"
    assert rows["unpaid"]["payment_status"] == "unpaid"
    assert rows["free"]["payment_status"] == "none"
    assert rows["free"]["expected_ship_date"] is None


def test_serializers_accept_datetime_and_date_objects():
    data = dashboard_logic.summarize(
        [
            order(
                created_at=datetime(2026, 12, 10, 10, tzinfo=timezone.utc),
            )
        ],
        [shipment(estimated_delivery_date=date(2026, 12, 14))],
        [],
        [ticket(reported_on=date(2026, 12, 9))],
        terms_days=30,
        today=TODAY,
    )

    assert data["recent_orders"][0]["created_at"] == "2026-12-10T10:00:00+00:00"
    assert data["recent_shipments"][0]["eta"] == "2026-12-14"
    assert data["open_tickets"][0]["reported_on"] == "2026-12-09"


# --- Trend chart --------------------------------------------------------------


def test_build_trend_zero_fills_every_day():
    trend = dashboard_logic.build_trend([], [], days=7, today=TODAY)

    assert trend["days"] == 7
    assert trend["start"] == "2026-12-05"
    assert trend["end"] == "2026-12-11"
    assert [point["date"] for point in trend["points"]] == [
        "2026-12-05",
        "2026-12-06",
        "2026-12-07",
        "2026-12-08",
        "2026-12-09",
        "2026-12-10",
        "2026-12-11",
    ]
    assert all(
        point["orders"] == 0 and point["revenue"] == 0
        for point in trend["points"]
    )
    assert trend["totals"] == {"orders": 0, "revenue": 0}
    assert trend["previous"] == {"orders": 0, "revenue": 0}


def test_build_trend_buckets_orders_and_payments_by_day():
    trend = dashboard_logic.build_trend(
        [
            order(id="o1", created_at="2026-12-11T01:00:00+00:00"),
            order(id="o2", created_at="2026-12-05T23:00:00+00:00"),
            # The day before the window belongs to the previous period only.
            order(id="o3", created_at="2026-12-04T10:00:00+00:00"),
            # Outside both windows.
            order(id="o4", created_at="2026-11-01T10:00:00+00:00"),
            order(id="o5", created_at=None),
        ],
        [
            payment(id="p1", received_on="2026-12-11", amount="100.50"),
            payment(id="p2", received_on="2026-12-11", amount=49.50),
            payment(id="p3", received_on="2026-12-05", amount="10"),
            payment(id="p4", received_on="2026-12-04", amount="300"),
        ],
        days=7,
        today=TODAY,
    )

    points = {point["date"]: point for point in trend["points"]}
    assert points["2026-12-11"] == {
        "date": "2026-12-11",
        "orders": 1,
        "revenue": 150.0,
    }
    assert points["2026-12-05"] == {
        "date": "2026-12-05",
        "orders": 1,
        "revenue": 10.0,
    }
    assert points["2026-12-10"]["orders"] == 0
    assert trend["totals"] == {"orders": 2, "revenue": 160.0}
    # The previous seven days (11-28 through 12-04) are compared separately.
    assert trend["previous"] == {"orders": 1, "revenue": 300.0}


def test_build_trend_uses_utc_calendar_days():
    # 22:00 on 12-04 in UTC-5 is 03:00 on 12-05 in UTC.
    trend = dashboard_logic.build_trend(
        [order(created_at="2026-12-04T22:00:00-05:00")],
        [],
        days=7,
        today=TODAY,
    )

    points = {point["date"]: point for point in trend["points"]}
    assert points["2026-12-05"]["orders"] == 1
    assert trend["totals"]["orders"] == 1


def test_summarize_includes_a_trend_only_when_requested():
    data = dashboard_logic.summarize(
        [], [], [], [], terms_days=30, today=TODAY
    )
    assert "trend" not in data

    data = dashboard_logic.summarize(
        [order(created_at="2026-12-11T01:00:00+00:00")],
        [],
        [],
        [],
        terms_days=30,
        today=TODAY,
        payments=[payment(received_on="2026-12-11", amount="25")],
        trend_days=7,
    )
    assert data["trend"]["days"] == 7
    assert data["trend"]["totals"] == {"orders": 1, "revenue": 25.0}


# --- Endpoint -----------------------------------------------------------------


def test_dashboard_requires_login(client, fake_db):
    response = client.get(URL)

    assert response.status_code == 401


@pytest.mark.parametrize("role", ["member", "admin"])
def test_dashboard_returns_org_scoped_data(client, auth, fake_db, role):
    headers = auth(role=role, org_id="org-9")
    fake_db["order_rows"] = [
        order(id="o1", status="pending"),
        order(id="o2", status="delivered"),
    ]
    fake_db["shipment_rows"] = [
        shipment(id="s1", status="packed"),
        shipment(id="s2", status="in_transit"),
    ]
    fake_db["inventory_rows"] = [inventory_item()]
    fake_db["ticket_rows"] = [ticket()]

    response = client.get(URL, headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["counts"]["open_orders"] == 1
    assert data["counts"]["ready_to_ship"] == 1
    assert data["counts"]["open_tickets"] == 1
    assert data["recent_orders"][0]["id"] == "o1"
    assert data["recent_shipments"][0]["id"] == "s1"
    # The default trend window is 30 days.
    assert data["trend"]["days"] == 30
    assert len(data["trend"]["points"]) == 30

    # Business queries are scoped to the caller's organization; inventory is
    # the shared catalogue and carries no org parameter.
    scoped = [
        params
        for sql, params in fake_db["query_calls"]
        if "from orders o" in sql.lower()
        or "from shipments s" in sql.lower()
        or "from trouble_tickets t" in sql.lower()
    ]
    assert scoped and all(params == ("org-9",) for params in scoped)
    payment_scoped = [
        params
        for sql, params in fake_db["query_calls"]
        if "from order_payments p" in sql.lower()
    ]
    assert payment_scoped and all(params[0] == "org-9" for params in payment_scoped)
    inventory_calls = [
        sql for sql, _ in fake_db["query_calls"] if "from inventory_items i" in sql.lower()
    ]
    assert inventory_calls and all("org_id" not in sql.lower() for sql in inventory_calls)


def test_dashboard_empty_state_is_all_zero(client, auth, fake_db):
    headers = auth()

    response = client.get(URL, headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert set(data["counts"].values()) == {0}
    assert data["recent_orders"] == []
    assert data["recent_shipments"] == []
    assert data["low_stock"] == []
    assert data["open_tickets"] == []
    assert data["trend"]["totals"] == {"orders": 0, "revenue": 0}
    assert data["trend"]["previous"] == {"orders": 0, "revenue": 0}


@pytest.mark.parametrize("range_key, days", [("7d", 7), ("30d", 30), ("90d", 90)])
def test_dashboard_range_selects_the_trend_window(
    client, auth, fake_db, range_key, days
):
    headers = auth()

    response = client.get(f"{URL}?range={range_key}", headers=headers)

    assert response.status_code == 200
    trend = response.get_json()["data"]["trend"]
    assert trend["days"] == days
    assert len(trend["points"]) == days


def test_dashboard_rejects_an_unknown_range(client, auth, fake_db):
    headers = auth()

    response = client.get(f"{URL}?range=bogus", headers=headers)

    assert response.status_code == 400
    assert response.get_json()["error"] == "range must be one of 7d, 30d, 90d"


def test_dashboard_trend_uses_payments_for_revenue(client, auth, fake_db):
    headers = auth()
    today = date.today().isoformat()
    fake_db["order_payment_rows"] = [
        payment(id="p1", received_on=today, amount="250.00"),
    ]

    response = client.get(f"{URL}?range=7d", headers=headers)

    assert response.status_code == 200
    trend = response.get_json()["data"]["trend"]
    assert trend["totals"]["revenue"] == 250.0
    assert trend["points"][-1] == {"date": today, "orders": 0, "revenue": 250.0}


def test_dashboard_maps_database_outage_to_503(client, auth, fake_db):
    headers = auth()
    fake_db["raise_on_query"] = psycopg.OperationalError("no connection")

    response = client.get(URL, headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
