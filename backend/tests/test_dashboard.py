"""Tests for the dashboard endpoint and its pure summary (REQ-004, NB-002).

Covers the counts (open orders, packed / in-transit / delayed shipments, low
stock, open and urgent tickets, overdue invoices), the recent/attention lists,
org scoping, auth, the empty state and the database-unreachable 503 path.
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
            "created_at": "2026-12-10T10:00:00+00:00",
        }
    ]
    # A delivered shipment shows the delivery date, not the estimate.
    assert data["recent_shipments"][0]["eta"] == "2026-12-09"
    assert data["recent_shipments"][0]["delivered"] is True
    assert data["open_tickets"][0]["reported_on"] == "2026-12-09"
    assert data["low_stock"][0]["quantity_available"] == 5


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


def test_dashboard_maps_database_outage_to_503(client, auth, fake_db):
    headers = auth()
    fake_db["raise_on_query"] = psycopg.OperationalError("no connection")

    response = client.get(URL, headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
