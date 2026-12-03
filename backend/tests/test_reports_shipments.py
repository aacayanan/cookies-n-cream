"""Tests for the shipment reports (C4, notebook UT-064/065).

Covers the three shipment-status reports: ready-to-ship (SHP-012),
shipped-but-not-delivered (SHP-013) and the lost/damaged period summary
(SHP-014). The print facility lands with C6; these are the JSON endpoints.

Also covers GEN-030: a customer shipping address cannot be changed once the
customer has a shipment, while every other edit stays allowed.
"""

import psycopg
import pytest


def order_row(**overrides):
    row = {
        "id": "order-1",
        "order_number": 42,
        "status": "ready_to_ship",
        "customer_id": "cust-1",
        "customer_name": "Harbor Creamery",
        "order_total": 250.00,
    }
    row.update(overrides)
    return row


def shipped_row(**overrides):
    row = {
        "id": "ship-1",
        "order_id": "order-1",
        "order_number": 42,
        "customer_name": "Harbor Creamery",
        "status": "in_transit",
        "tracking_number": "TRK-1",
        "shipped_at": "2026-12-01T00:00:00+00:00",
        "estimated_delivery_date": "2026-12-10",
        "destination_city": "Seattle",
        "destination_state": "WA",
    }
    row.update(overrides)
    return row


def loss_row(**overrides):
    row = {
        "id": "loss-1",
        "problem_type": "damaged",
        "description": "Crushed pallet",
        "cost": 120.00,
        "reported_at": "2026-12-01T00:00:00+00:00",
        "shipment_id": "ship-1",
        "vendor_name": "Polar Parcel",
        "order_number": 42,
        "customer_name": "Harbor Creamery",
    }
    row.update(overrides)
    return row


# --- SHP-012: the ready-to-ship report -----------------------------------------


def test_the_ready_to_ship_report_lists_unshipped_ready_orders(
    client, auth, fake_db
):
    headers = auth(role="member")
    fake_db["order_rows"] = [order_row()]

    response = client.get("/api/reports/shipments/ready-to-ship", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data[0]["order_number"] == 42
    assert data[0]["customer_name"] == "Harbor Creamery"
    assert data[0]["order_total"] == 250.00


def test_the_ready_to_ship_report_only_covers_ready_orders(client, auth, fake_db):
    headers = auth(role="member")

    client.get("/api/reports/shipments/ready-to-ship", headers=headers)

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from orders" in sql.lower()
    )
    assert "o.status = 'ready_to_ship'" in sql
    assert "not exists" in sql


def test_the_ready_to_ship_report_is_scoped_to_the_organization(
    client, auth, fake_db
):
    headers = auth(role="member", org_id="org-9")

    client.get("/api/reports/shipments/ready-to-ship", headers=headers)

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from orders" in sql.lower()
    )
    assert "o.org_id = %s" in sql
    assert params[0] == "org-9"


# --- SHP-013: the shipped-not-delivered report --------------------------------


def test_the_shipped_not_delivered_report_lists_open_shipments(
    client, auth, fake_db
):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipped_row()]

    response = client.get(
        "/api/reports/shipments/shipped-not-delivered", headers=headers
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data[0]["shipment_id"] == "ship-1"
    assert data[0]["status"] == "in_transit"


def test_the_shipped_not_delivered_report_excludes_delivered_shipments(
    client, auth, fake_db
):
    headers = auth(role="member")

    client.get("/api/reports/shipments/shipped-not-delivered", headers=headers)

    sql, _ = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipments" in sql.lower()
    )
    assert "s.delivered_at is null" in sql
    assert "s.status in ('shipped', 'in_transit', 'delayed')" in sql


def test_the_shipped_not_delivered_report_accepts_a_date_range(
    client, auth, fake_db
):
    headers = auth(role="member")

    client.get(
        "/api/reports/shipments/shipped-not-delivered"
        "?shipped_from=2026-12-01&shipped_to=2026-12-31",
        headers=headers,
    )

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipments" in sql.lower()
    )
    assert "s.shipped_at >= %s" in sql
    assert "s.shipped_at <= %s" in sql
    assert "2026-12-01" in params
    assert "2026-12-31" in params


# --- SHP-014: the lost/damaged period summary ---------------------------------


def test_the_lost_damaged_report_groups_by_problem_type(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["loss_damage_rows"] = [
        loss_row(),
        loss_row(
            id="loss-2",
            problem_type="lost",
            cost=80.00,
            reported_at="2026-12-02T00:00:00+00:00",
        ),
    ]

    response = client.get(
        "/api/reports/shipments/lost-damaged?from=2026-12-01&to=2026-12-31",
        headers=headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert len(body["data"]) == 2
    assert body["summary"]["counts"] == {"lost": 1, "damaged": 1}
    assert body["summary"]["total_cost"]["damaged"] == 120.0
    assert body["summary"]["total_cost"]["lost"] == 80.0
    assert body["summary"]["grand_total"] == 200.0


def test_the_lost_damaged_report_rejects_a_reversed_period(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get(
        "/api/reports/shipments/lost-damaged?from=2026-12-31&to=2026-12-01",
        headers=headers,
    )

    assert response.status_code == 400
    assert "must not be after its end" in response.get_json()["error"]


def test_the_reports_report_an_unavailable_database(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get(
        "/api/reports/shipments/ready-to-ship", headers=headers
    )

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"


def test_the_reports_require_authentication(client, fake_db):
    response = client.get("/api/reports/shipments/lost-damaged")

    assert response.status_code == 401


# --- GEN-030: the shipping address is frozen once a shipment exists -----------


CUSTOMER_PAYLOAD = {
    "name": "Harbor Creamery",
    "email": "orders@harbor.example",
    "phone": "555-0142",
    "status": "ok",
    "notes": None,
    "shipping_address": {
        "address_line_1": "1200 Harbor Blvd",
        "address_line_2": None,
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98104",
        "region_id": "region-1",
    },
    "billing_address": {
        "address_line_1": "PO Box 99",
        "address_line_2": None,
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98111",
        "region_id": None,
    },
}


def stored_address(**overrides):
    row = {
        "customer_id": "cust-1",
        "kind": "shipping",
        "address_line_1": "1200 Harbor Blvd",
        "address_line_2": None,
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98104",
        "region_id": "region-1",
    }
    row.update(overrides)
    return row


def test_a_shipping_address_change_is_refused_after_a_shipment(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = [{"id": "ship-1"}]

    payload = {
        **CUSTOMER_PAYLOAD,
        "shipping_address": {
            **CUSTOMER_PAYLOAD["shipping_address"],
            "address_line_1": "999 Elsewhere St",
        },
    }

    response = client.put("/api/customers/cust-1", json=payload, headers=headers)

    assert response.status_code == 409
    assert "cannot be changed after a shipment" in response.get_json()["error"]
    assert fake_db["transaction_executes"] == []


def test_a_shipping_address_change_is_allowed_without_a_shipment(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = []

    payload = {
        **CUSTOMER_PAYLOAD,
        "shipping_address": {
            **CUSTOMER_PAYLOAD["shipping_address"],
            "address_line_1": "999 Elsewhere St",
        },
    }

    response = client.put("/api/customers/cust-1", json=payload, headers=headers)

    assert response.status_code == 200


def test_a_region_change_is_refused_after_a_shipment(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = [{"id": "ship-1"}]

    payload = {
        **CUSTOMER_PAYLOAD,
        "shipping_address": {
            **CUSTOMER_PAYLOAD["shipping_address"],
            "region_id": "region-2",
        },
    }

    response = client.put("/api/customers/cust-1", json=payload, headers=headers)

    assert response.status_code == 409


def test_a_billing_address_change_is_never_refused(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = [{"id": "ship-1"}]

    payload = {
        **CUSTOMER_PAYLOAD,
        "billing_address": {
            **CUSTOMER_PAYLOAD["billing_address"],
            "address_line_1": "PO Box 100",
        },
    }

    response = client.put("/api/customers/cust-1", json=payload, headers=headers)

    assert response.status_code == 200


def test_a_non_address_change_is_never_refused(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = [{"id": "ship-1"}]

    payload = {**CUSTOMER_PAYLOAD, "name": "Harbor Creamery LLC"}

    response = client.put("/api/customers/cust-1", json=payload, headers=headers)

    assert response.status_code == 200


def test_the_shipment_check_is_scoped_to_the_callers_organization(
    client, auth, fake_db
):
    headers = auth(role="admin", org_id="org-9")
    fake_db["customer_address_rows"] = [stored_address()]
    fake_db["shipment_rows"] = [{"id": "ship-1"}]

    payload = {
        **CUSTOMER_PAYLOAD,
        "shipping_address": {
            **CUSTOMER_PAYLOAD["shipping_address"],
            "address_line_1": "999 Elsewhere St",
        },
    }

    client.put("/api/customers/cust-1", json=payload, headers=headers)

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipments" in sql.lower()
    )
    assert "o.org_id = %s" in sql
    assert "org-9" in params
