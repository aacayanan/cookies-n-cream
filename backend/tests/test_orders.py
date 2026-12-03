"""Order-entry route tests (C3): totals, limits, reservations, payments.

Offline, like the rest of the suite — `fake_db` routes the SQL seam by table.
"""

from decimal import Decimal

import psycopg
import pytest

VALID_ORDER = {
    "customer_id": "cust-1",
    "lines": [{"inventory_item_id": "inv-1", "quantity": 2}],
    "requested_shipping_type": "frozen",
    "requested_receipt_date": "2026-12-20",
    "expected_ship_date": "2026-12-15",
}


def inventory_row(**overrides):
    row = {
        "id": "inv-1",
        "name": "Quart Case",
        "sku": "QC-1",
        "unit_price": 100.0,
        "quantity_on_hand": 10,
        "quantity_committed": 0,
        "quantity_available": 10,
        "flavor_name": "Vanilla",
        "container_size_name": "Quart",
    }
    row.update(overrides)
    return row


def order_row(**overrides):
    row = {
        "id": "order-1",
        "order_number": 42,
        "status": "processing",
        "customer_id": "cust-1",
        "notes": None,
        "requested_shipping_type": "frozen",
        "requested_receipt_date": "2026-12-20",
        "expected_ship_date": "2026-12-15",
        "subtotal_amount": 200.0,
        "shipping_cost": 0.0,
        "billed_shipping_amount": 0.0,
        "shipping_adjustment_amount": 0.0,
        "total_amount": 200.0,
        "payment_received_at": None,
    }
    row.update(overrides)
    return row


def executed_sql(fake_db):
    return [sql.lower() for sql, _params in fake_db["transaction_executes"]]


def find_execute(fake_db, needle):
    for sql, params in fake_db["transaction_executes"]:
        if needle.lower() in sql.lower():
            return sql, params
    raise AssertionError(f"no statement containing {needle!r} was executed")


# --- Auth and roles -----------------------------------------------------------


def test_orders_require_authentication(client):
    assert client.get("/api/orders").status_code == 401
    assert client.post("/api/orders", json=VALID_ORDER).status_code == 401


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("patch", "/api/orders/order-1", {}),
        ("post", "/api/orders/order-1/cancel", None),
        ("post", "/api/orders/order-1/payments", {"received_on": "2026-12-02"}),
    ],
)
def test_member_cannot_modify_cancel_or_record_payment(
    client, auth, fake_db, method, path, payload
):
    headers = auth(role="member")
    response = getattr(client, method)(path, json=payload, headers=headers)
    assert response.status_code == 403
    assert fake_db["transaction_executes"] == []


def test_member_can_create_and_read_orders(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["inventory_rows"] = [inventory_row()]

    response = client.post("/api/orders", json=VALID_ORDER, headers=headers)
    assert response.status_code == 201

    fake_db["order_rows"] = [order_row()]
    fake_db["customer_rows"] = [
        {"id": "cust-1", "name": "Creamery", "status": "ok"}
    ]
    assert client.get("/api/orders", headers=headers).status_code == 200


# --- Create: server-side totals and validation --------------------------------


def test_create_order_computes_totals_server_side(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1", user_id="admin-1")
    fake_db["inventory_rows"] = [inventory_row(unit_price=100.0)]
    fake_db["new_order"] = {"id": "order-new", "order_number": 100}

    payload = {
        **VALID_ORDER,
        # A tampered client price/total must be ignored.
        "unit_price": 0.01,
        "subtotal_amount": 0.01,
        "shipping_cost": 0.01,
        "total_amount": 0.01,
    }
    response = client.post("/api/orders", json=payload, headers=headers)

    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["subtotal_amount"] == "200.00"
    assert data["total_amount"] == "200.00"
    assert data["shipping_cost"] == "0.00"

    _sql, params = find_execute(fake_db, "insert into orders")
    assert Decimal("200.00") in params
    assert 0.01 not in params  # the client's tampered values never reach the row
    assert params[0] == "org-1"  # org from the session, not the body
    assert params[-1] == "admin-1"  # audit user from the session


def test_create_order_reserves_stock_and_writes_a_reservation(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["inventory_rows"] = [inventory_row()]

    response = client.post("/api/orders", json=VALID_ORDER, headers=headers)

    assert response.status_code == 201
    sqls = executed_sql(fake_db)
    assert any(
        "update inventory_items" in sql and "quantity_committed + %s" in sql
        for sql in sqls
    )
    assert any("insert into inventory_reservations" in sql for sql in sqls)


@pytest.mark.parametrize(
    ("status", "unit_price", "expected"),
    [
        ("ok", "3000.00", 201),
        ("ok", "3000.01", 400),
        ("shaky", "500.00", 201),
        ("shaky", "500.01", 400),
        ("preferred", "3000.01", 201),
    ],
)
def test_order_limits_by_customer_status(
    client, auth, fake_db, status, unit_price, expected
):
    headers = auth(role="admin")
    fake_db["customer_lookup_row"] = {
        "id": "cust-1",
        "name": "Creamery",
        "status": status,
    }
    fake_db["inventory_rows"] = [
        inventory_row(unit_price=unit_price, quantity_on_hand=1, quantity_available=1)
    ]
    payload = {
        "customer_id": "cust-1",
        "lines": [{"inventory_item_id": "inv-1", "quantity": 1}],
    }

    response = client.post("/api/orders", json=payload, headers=headers)

    assert response.status_code == expected


def test_unknown_customer_is_404(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["customer_lookup_row"] = None

    response = client.post("/api/orders", json=VALID_ORDER, headers=headers)

    assert response.status_code == 404


def test_incomplete_customer_shipping_address_blocks_the_order(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["shipping_address_row"] = None

    response = client.post("/api/orders", json=VALID_ORDER, headers=headers)

    assert response.status_code == 400
    assert "shipping address" in response.get_json()["error"].lower()


@pytest.mark.parametrize(
    "lines",
    [
        [],
        [{"inventory_item_id": "inv-1", "quantity": 0}],
        [{"inventory_item_id": "inv-1", "quantity": -2}],
        [{"inventory_item_id": "", "quantity": 1}],
    ],
)
def test_invalid_order_lines_are_rejected(client, auth, fake_db, lines):
    headers = auth(role="admin")
    payload = {"customer_id": "cust-1", "lines": lines}

    response = client.post("/api/orders", json=payload, headers=headers)

    assert response.status_code == 400
    assert fake_db["transaction_executes"] == []


def test_shortage_returns_available_quantity_and_eta(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["inventory_rows"] = [inventory_row(quantity_available=1)]
    # The conditional reserve update matches no row.
    fake_db["available_row"] = None
    fake_db["planned_receipt_rows"] = [
        {"inventory_item_id": "inv-1", "expected_date": "2026-12-10"}
    ]

    response = client.post(
        "/api/orders",
        json={
            "customer_id": "cust-1",
            "lines": [{"inventory_item_id": "inv-1", "quantity": 5}],
        },
        headers=headers,
    )

    assert response.status_code == 409
    body = response.get_json()
    assert body["error"] == "Insufficient inventory"
    assert body["shortage"][0]["requested_quantity"] == 5
    assert body["shortage"][0]["available_quantity"] == 0
    assert body["shortage"][0]["expected_date"] == "2026-12-10"


def test_database_unavailable_is_503(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get("/api/orders", headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"


# --- Read ---------------------------------------------------------------------


def test_list_orders_keeps_the_c4_items_shape_and_adds_c3_fields(
    client, auth, fake_db
):
    headers = auth(role="member")
    fake_db["order_rows"] = [order_row()]
    fake_db["order_item_rows"] = [
        {
            "id": "oi-1",
            "order_id": "order-1",
            "inventory_item_id": "inv-1",
            "quantity": 2,
            "unit_price": 100.0,
        }
    ]
    fake_db["customer_rows"] = [
        {"id": "cust-1", "name": "Creamery", "status": "ok"}
    ]
    fake_db["inventory_rows"] = [inventory_row()]

    response = client.get("/api/orders", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"][0]
    assert data["customer_id"] == "cust-1"
    assert data["customer_name"] == "Creamery"
    # The C4 shipment form reads this exact shape.
    assert data["items"] == [
        {
            "id": "oi-1",
            "inventory_item_id": "inv-1",
            "name": "Quart Case",
            "sku": "QC-1",
            "quantity": 2,
            "unit_price": 100.0,
        }
    ]
    assert data["order_items"][0]["inventory"]["flavor_name"] == "Vanilla"
    assert data["total_amount"] == "200.00"


def test_order_detail_includes_addresses_and_payments(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["order_rows"] = [order_row()]
    fake_db["order_item_rows"] = []
    fake_db["customer_rows"] = [
        {"id": "cust-1", "name": "Creamery", "status": "ok"}
    ]
    fake_db["customer_address_rows"] = [
        {
            "customer_id": "cust-1",
            "kind": "shipping",
            "address_line_1": "1 Main St",
            "address_line_2": None,
            "city": "Seattle",
            "state": "WA",
            "postal_code": "98101",
            "region_id": None,
        }
    ]
    fake_db["order_payment_rows"] = [
        {"order_id": "order-1", "amount": 50.0, "received_on": "2026-12-02"}
    ]

    response = client.get("/api/orders/order-1", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["shipping_address"]["address_line_1"] == "1 Main St"
    assert data["payments"][0]["amount"] == 50.0


# --- Modify, cancel, payments -------------------------------------------------


def test_cancel_unshipped_order_releases_reservations(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["order_row"] = order_row()
    fake_db["inventory_reservation_rows"] = [
        {
            "id": "res-1",
            "inventory_item_id": "inv-1",
            "quantity": 2,
            "consumed_quantity": 0,
        }
    ]

    response = client.post("/api/orders/order-1/cancel", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "cancelled"
    sqls = executed_sql(fake_db)
    assert any("quantity_committed - %s" in sql for sql in sqls)
    assert any("set status = 'cancelled'" in sql for sql in sqls)


def test_cancel_after_shipment_bills_incurred_shipping(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["order_row"] = order_row(status="shipped")
    fake_db["shipment_rows"] = [
        {"id": "ship-1", "status": "shipped", "shipping_cost": 40.0}
    ]
    fake_db["shipment_box_item_rows"] = [
        {"order_item_id": "oi-1", "quantity": 2}
    ]

    response = client.post("/api/orders/order-1/cancel", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["shipping_cost"] == "40.00"
    assert data["total_amount"] == "40.00"  # ORD-014: shipping already incurred


def test_record_payment_syncs_to_shipments(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["order_row"] = {"id": "order-1"}

    response = client.post(
        "/api/orders/order-1/payments",
        json={"received_on": "2026-12-02", "amount": 50},
        headers=headers,
    )

    assert response.status_code == 201
    sqls = executed_sql(fake_db)
    assert any("insert into order_payments" in sql for sql in sqls)
    assert any("update orders" in sql and "payment_received_at" in sql for sql in sqls)
    assert any("update shipments" in sql and "payment_received_at" in sql for sql in sqls)


def test_negative_payment_is_rejected(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.post(
        "/api/orders/order-1/payments",
        json={"received_on": "2026-12-02", "amount": -5},
        headers=headers,
    )

    assert response.status_code == 400


# --- Availability and the shortage ticket ------------------------------------


def test_availability_reports_shortage_and_eta(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["inventory_rows"] = [
        {
            "id": "inv-1",
            "quantity_on_hand": 10,
            "quantity_committed": 8,
            "quantity_available": 2,
        }
    ]
    fake_db["planned_receipt_rows"] = [
        {"inventory_item_id": "inv-1", "expected_date": "2026-12-10"}
    ]

    response = client.post(
        "/api/orders/availability",
        json={
            "customer_id": "cust-1",
            "lines": [{"inventory_item_id": "inv-1", "quantity": 5}],
        },
        headers=headers,
    )

    assert response.status_code == 200
    [line] = response.get_json()["data"]
    assert line["available_quantity"] == 2
    assert line["sufficient"] is False
    assert line["expected_date"] == "2026-12-10"


def test_user_can_request_a_shortage_ticket(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["inventory_rows"] = [{"id": "inv-1", "name": "Vanilla carton", "quantity_available": 4}]

    response = client.post(
        "/api/orders/shortage-ticket",
        json={
            "customer_id": "cust-1",
            "lines": [{"inventory_item_id": "inv-1", "quantity": 5}],
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["id"] == "ticket-1"
    assert any("insert into trouble_tickets" in sql for sql in executed_sql(fake_db))


def test_admin_can_edit_order_metadata_before_shipment(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["order_row"] = order_row(customer_status="ok")

    response = client.patch(
        "/api/orders/order-1",
        json={"notes": "Call before delivery", "requested_shipping_type": "frozen"},
        headers=headers,
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["shipping_cost"] == "0.00"
    assert data["total_amount"] == "200.00"
    assert any("update orders" in sql for sql in executed_sql(fake_db))
