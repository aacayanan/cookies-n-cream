"""Tests for the shipment API (C4, notebook UT-053..UT-063).

Covers the org-scoped shipment list and its filters (SHP-007), creating a
shipment with boxes and a per-box method (SHP-002/003), the status-transition
rules and the member's acknowledge-only role (DEC-002, DEC-022), the activity
history (NB-004), the lost/damaged record and the trouble ticket it generates
(SHP-008/009), reshipment traceability (SHP-010), and the database-unreachable
503 path.
"""

import psycopg
import pytest

import app as app_module


def shipment_row(**overrides):
    row = {
        "id": "ship-1",
        "org_id": "org-1",
        "order_id": "order-1",
        "carrier": "Polar Parcel",
        "tracking_number": "TRK-1",
        "status": "packed",
        "shipped_at": None,
        "estimated_delivery_date": "2026-12-10",
        "delivered_at": None,
        "payment_received_at": None,
        "shipping_cost": 42.50,
        "destination_address_id": "addr-1",
        "destination_address_line_1": "1200 Harbor Blvd",
        "destination_address_line_2": None,
        "destination_city": "Seattle",
        "destination_state": "WA",
        "destination_postal_code": "98104",
        "destination_region_id": "region-1",
        "reshipment_of_shipment_id": None,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
        # joined from the order and the customer
        "order_number": 42,
        "order_status": "ready_to_ship",
        "customer_id": "cust-1",
        "customer_name": "Harbor Creamery",
    }
    row.update(overrides)
    return row


def box_row(**overrides):
    row = {
        "id": "box-1",
        "shipment_id": "ship-1",
        "box_number": 1,
        "shipping_method_id": "method-1",
        "shipping_method_name": "Frozen LTL",
        "shipping_vendor_id": "vendor-1",
        "shipping_vendor_name": "Polar Parcel",
        "shipping_vendor_rating": "preferred",
        "shipping_cost": 42.50,
        "notes": None,
    }
    row.update(overrides)
    return row


def event_row(**overrides):
    row = {
        "id": "event-1",
        "shipment_id": "ship-1",
        "status": "packed",
        "location": None,
        "notes": "Boxes sealed",
        "occurred_at": "2026-12-02T00:00:00+00:00",
        "created_by": "u-1",
    }
    row.update(overrides)
    return row


def loss_damage_row(**overrides):
    row = {
        "id": "loss-1",
        "shipment_id": "ship-1",
        "shipment_box_id": "box-1",
        "problem_type": "damaged",
        "description": "Crushed pallet",
        "shipping_vendor_id": "vendor-1",
        "shipping_vendor_name": "Polar Parcel",
        "cost": 120.00,
        "ticket_id": "ticket-1",
        "ticket_number": 101,
        "reported_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


VALID_BOX = {
    "shipping_method_id": "method-1",
    "shipping_vendor_id": "vendor-1",
    "items": [{"order_item_id": "oi-1", "quantity": 4}],
}


def shipment_query(fake_db):
    """The first query against the `shipments` table."""
    return next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipments" in sql.lower()
    )


def transaction_sql(fake_db):
    """Every statement executed inside the transaction, in order."""
    return [sql for sql, _ in fake_db["transaction_executes"]]


# --- Authentication -----------------------------------------------------------


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/shipments"),
        ("get", "/api/shipments/ship-1"),
        ("post", "/api/shipments"),
        ("put", "/api/shipments/ship-1"),
        ("post", "/api/shipments/ship-1/events"),
        ("post", "/api/shipments/ship-1/loss-damage"),
    ],
)
def test_shipment_routes_reject_missing_authorization(client, fake_db, method, path):
    response = getattr(client, method)(path)

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


def test_shipment_routes_reject_unknown_token(client, monkeypatch):
    monkeypatch.setattr(app_module.auth_store, "resolve_token", lambda token: None)

    response = client.get(
        "/api/shipments", headers={"Authorization": "Bearer nope"}
    )

    assert response.status_code == 401


# --- The role matrix (DEC-002, DEC-022) ----------------------------------------


def test_member_can_list_shipments(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.get("/api/shipments", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data[0]["id"] == "ship-1"
    assert data[0]["status"] == "packed"


def test_member_can_read_one_shipment(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.get("/api/shipments/ship-1", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"]["tracking_number"] == "TRK-1"


def test_member_can_acknowledge_delivery(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row(status="shipped")]

    response = client.put(
        "/api/shipments/ship-1", json={"status": "delivered"}, headers=headers
    )

    assert response.status_code == 200


def test_member_can_report_a_delay(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row(status="in_transit")]

    response = client.put(
        "/api/shipments/ship-1", json={"status": "delayed"}, headers=headers
    )

    assert response.status_code == 200


def test_member_cannot_move_a_shipment_to_an_internal_status(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row(status="shipped")]

    response = client.put(
        "/api/shipments/ship-1", json={"status": "in_transit"}, headers=headers
    )

    assert response.status_code == 403
    assert (
        response.get_json()["error"]
        == "You do not have permission to perform this action"
    )


def test_member_cannot_change_tracking_details(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.put(
        "/api/shipments/ship-1",
        json={"tracking_number": "TRK-999"},
        headers=headers,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("post", "/api/shipments", {"order_id": "order-1", "boxes": [VALID_BOX]}),
        (
            "post",
            "/api/shipments/ship-1/loss-damage",
            {
                "problem_type": "lost",
                "description": "Missing",
                "shipping_vendor_id": "vendor-1",
                "cost": 10,
            },
        ),
    ],
    ids=["create", "loss-damage"],
)
def test_member_cannot_perform_admin_shipment_actions(
    client, auth, fake_db, method, path, payload
):
    headers = auth(role="member")

    response = getattr(client, method)(path, json=payload, headers=headers)

    assert response.status_code == 403
    assert fake_db["transaction_executes"] == []


def test_admin_can_create_a_shipment(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["id"] == "ship-1"


def test_create_shipment_records_the_stock_movement_without_a_reservation(
    client, auth, fake_db
):
    """A pre-C3 order has no reservation; shipping it must still succeed.

    This is the regression behind "Unable to create shipment": the old
    consumption helper raised when `quantity_committed` was 0, which the route
    reported as a 502. The physical stock movement is written either way.
    """
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row()]
    # The default fake order line has no `reservation_remaining`, i.e. the
    # legacy/unreserved case.
    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 201
    sqls = [sql.lower() for sql in transaction_sql(fake_db)]
    assert any("apply_inventory_movement" in sql for sql in sqls)
    assert any(
        "'shipment'::public.inventory_movement_type" in sql for sql in sqls
    )


def test_create_shipment_consumes_a_reservation_when_present(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row()]
    fake_db["order_item_rows"] = [
        {
            "id": "oi-1",
            "order_id": "order-1",
            "inventory_item_id": "inv-1",
            "quantity": 10,
            "unit_price": 100.0,
            "already_shipped": 0,
            "reservation_remaining": 10,
        }
    ]

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 201
    sqls = [sql.lower() for sql in transaction_sql(fake_db)]
    assert any(
        "quantity_committed = greatest(quantity_committed - %s, 0)" in sql
        for sql in sqls
    )
    assert any("update inventory_reservations" in sql for sql in sqls)


# --- SHP-007: querying shipments ---------------------------------------------


def test_shipment_list_applies_the_customer_glob(client, auth, fake_db):
    headers = auth(role="member")

    client.get("/api/shipments?customer=Sm*", headers=headers)

    sql, params = shipment_query(fake_db)
    assert "c.name ilike %s" in sql
    assert "%Sm%" in params


def test_shipment_list_filters_by_city_and_status(client, auth, fake_db):
    headers = auth(role="member")

    client.get("/api/shipments?city=Seattle&status=in_transit", headers=headers)

    sql, params = shipment_query(fake_db)
    assert "s.destination_city ilike %s" in sql
    assert "s.status = %s::public.shipment_status" in sql
    assert "%Seattle%" in params
    assert "in_transit" in params


def test_shipment_list_filters_by_date_ranges(client, auth, fake_db):
    headers = auth(role="member")

    client.get(
        "/api/shipments?shipped_from=2026-12-01&shipped_to=2026-12-31"
        "&expected_from=2026-12-10",
        headers=headers,
    )

    sql, params = shipment_query(fake_db)
    assert "s.shipped_at >= %s" in sql
    assert "s.shipped_at <= %s" in sql
    assert "s.estimated_delivery_date >= %s" in sql
    assert "2026-12-01" in params
    assert "2026-12-31" in params


def test_shipment_list_is_scoped_to_the_callers_organization(client, auth, fake_db):
    headers = auth(role="member", org_id="org-9")

    client.get("/api/shipments", headers=headers)

    sql, params = shipment_query(fake_db)
    assert "s.org_id = %s" in sql
    assert params[0] == "org-9"


def test_shipment_list_reports_an_unknown_shipment_as_not_found(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get("/api/shipments/ship-404", headers=headers)

    assert response.status_code == 404
    assert response.get_json()["error"] == "Shipment not found"


# --- Creating a shipment (SHP-002/003) ----------------------------------------


@pytest.mark.parametrize(
    "payload,expected",
    [
        ({}, "Order is required"),
        ({"order_id": "order-1"}, "At least one box is required"),
        (
            {"order_id": "order-1", "boxes": [{"shipping_vendor_id": "v-1"}]},
            "Box 1 needs a shipping method",
        ),
        (
            {"order_id": "order-1", "boxes": [{"shipping_method_id": "m-1"}]},
            "Box 1 needs a shipping vendor",
        ),
        (
            {
                "order_id": "order-1",
                "boxes": [{"shipping_method_id": "m-1", "shipping_vendor_id": "v-1"}],
            },
            "Box 1 needs at least one order line",
        ),
        (
            {
                "order_id": "order-1",
                "boxes": [
                    {
                        "shipping_method_id": "m-1",
                        "shipping_vendor_id": "v-1",
                        "items": [{"order_item_id": "oi-1", "quantity": 0}],
                    }
                ],
            },
            "Box 1 has an order line without a quantity",
        ),
    ],
    ids=["no-order", "no-boxes", "no-method", "no-vendor", "no-items", "no-quantity"],
)
def test_create_shipment_rejects_an_incomplete_payload(
    client, auth, fake_db, payload, expected
):
    headers = auth(role="admin")

    response = client.post("/api/shipments", json=payload, headers=headers)

    assert response.status_code == 400
    assert expected in response.get_json()["error"]
    assert fake_db["transaction_executes"] == []


def test_create_shipment_derives_the_cost_from_the_rate(client, auth, fake_db):
    """The client cannot set the shipping cost — it comes from the rate."""
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments",
        json={
            "order_id": "order-1",
            "boxes": [VALID_BOX],
            "shipping_cost": 9999.99,
        },
        headers=headers,
    )

    assert response.status_code == 201

    executed = transaction_sql(fake_db)
    insert_shipment = next(
        sql for sql in executed if "insert into shipments" in sql
    )
    assert "shipping_cost" in insert_shipment

    # The rate, not the client value, is what reaches the insert.
    params = next(
        params
        for sql, params in fake_db["transaction_executes"]
        if "insert into shipments" in sql
    )
    assert 42.50 in params
    assert 9999.99 not in params


def test_create_shipment_rejects_a_vendor_not_authorized_for_the_method(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["pairing_row"] = {
        "method_id": "method-1",
        "method_type": "frozen",
        "method_region": "region-1",
        "vendor_id": "vendor-1",
        "vendor_type": "dry",
        "vendor_region": "region-1",
    }

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 400
    assert "not authorized" in response.get_json()["error"]


def test_create_shipment_rejects_a_method_invalid_for_the_region(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["pairing_row"] = {
        "method_id": "method-1",
        "method_type": "frozen",
        "method_region": "region-2",
        "vendor_id": "vendor-1",
        "vendor_type": "frozen",
        "vendor_region": "region-2",
    }

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 400
    assert "destination region" in response.get_json()["error"]


def test_create_shipment_rejects_a_missing_rate(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["rate_row"] = None

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 400
    assert "No shipping rate" in response.get_json()["error"]


def test_create_shipment_ships_more_than_the_order_line_holds(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["order_item_rows"] = [
        {"id": "oi-1", "quantity": 2, "already_shipped": 0}
    ]

    response = client.post(
        "/api/shipments",
        json={
            "order_id": "order-1",
            "boxes": [
                {
                    **VALID_BOX,
                    "items": [{"order_item_id": "oi-1", "quantity": 4}],
                }
            ],
        },
        headers=headers,
    )

    assert response.status_code == 400
    assert "more of an order line than" in response.get_json()["error"]


def test_create_shipment_rejects_an_order_line_from_another_order(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["order_item_rows"] = []

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 400
    assert "does not belong to this order" in response.get_json()["error"]


def test_create_shipment_starts_the_activity_history(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    assert response.status_code == 201
    assert any(
        "insert into shipment_events" in sql for sql in transaction_sql(fake_db)
    )


def test_create_shipment_freezes_the_destination(client, auth, fake_db):
    headers = auth(role="admin")

    client.post(
        "/api/shipments",
        json={"order_id": "order-1", "boxes": [VALID_BOX]},
        headers=headers,
    )

    sql = next(
        sql
        for sql in transaction_sql(fake_db)
        if "insert into shipments" in sql
    )
    assert "destination_address_line_1" in sql
    assert "destination_region_id" in sql


def test_create_shipment_records_the_reshipment_link(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments",
        json={
            "order_id": "order-1",
            "boxes": [VALID_BOX],
            "reshipment_of_shipment_id": "ship-original",
        },
        headers=headers,
    )

    assert response.status_code == 201
    sql = next(
        sql for sql in transaction_sql(fake_db) if "insert into shipments" in sql
    )
    assert "reshipment_of_shipment_id" in sql


def test_create_shipment_rejects_a_reshipment_from_another_order(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["reshipment_row"] = None

    response = client.post(
        "/api/shipments",
        json={
            "order_id": "order-1",
            "boxes": [VALID_BOX],
            "reshipment_of_shipment_id": "ship-other",
        },
        headers=headers,
    )

    assert response.status_code == 400
    assert "original shipment was not found" in response.get_json()["error"]


def test_create_shipment_rejects_a_duplicate_tracking_number(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["execute_raise_on"] = "insert into shipments"
    fake_db["execute_raise"] = psycopg.errors.UniqueViolation("duplicate key")

    response = client.post(
        "/api/shipments",
        json={
            "order_id": "order-1",
            "boxes": [VALID_BOX],
            "tracking_number": "TRK-1",
        },
        headers=headers,
    )

    assert response.status_code == 409
    assert "tracking number" in response.get_json()["error"]


# --- Status transitions (DEC-022) ---------------------------------------------


@pytest.mark.parametrize(
    "current,target",
    [
        ("pending", "packed"),
        ("packed", "shipped"),
        ("shipped", "in_transit"),
        ("shipped", "delivered"),
        ("in_transit", "delayed"),
        ("delayed", "in_transit"),
    ],
    ids=[
        "pending-to-packed",
        "packed-to-shipped",
        "shipped-to-in-transit",
        "shipped-to-delivered",
        "in-transit-to-delayed",
        "delayed-to-in-transit",
    ],
)
def test_admin_may_apply_an_allowed_transition(
    client, auth, fake_db, current, target
):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row(status=current)]

    response = client.put(
        "/api/shipments/ship-1", json={"status": target}, headers=headers
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "current,target",
    [
        ("pending", "shipped"),
        ("shipped", "packed"),
        ("delivered", "in_transit"),
        ("cancelled", "packed"),
    ],
    ids=[
        "skips-a-step",
        "goes-backwards",
        "leaves-a-terminal-state",
        "cancelled-is-terminal",
    ],
)
def test_an_invalid_transition_is_rejected(client, auth, fake_db, current, target):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row(status=current)]

    response = client.put(
        "/api/shipments/ship-1", json={"status": target}, headers=headers
    )

    assert response.status_code == 400
    assert "cannot move from" in response.get_json()["error"]


def test_an_unknown_status_is_rejected(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.put(
        "/api/shipments/ship-1", json={"status": "teleported"}, headers=headers
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Status is not valid"


# --- Activity history (NB-004) ------------------------------------------------


def test_a_status_change_appends_an_event(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row(status="packed")]

    client.put(
        "/api/shipments/ship-1", json={"status": "shipped"}, headers=headers
    )

    assert any(
        "insert into shipment_events" in sql for sql in transaction_sql(fake_db)
    )


def test_the_shipment_detail_includes_the_activity_history(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]
    fake_db["shipment_event_rows"] = [event_row()]

    response = client.get("/api/shipments/ship-1", headers=headers)

    assert response.status_code == 200
    events = response.get_json()["data"]["events"]
    assert events[0]["notes"] == "Boxes sealed"


def test_a_member_may_append_a_note_event(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.post(
        "/api/shipments/ship-1/events",
        json={"notes": "Received, thanks"},
        headers=headers,
    )

    assert response.status_code == 201


def test_a_member_may_not_append_a_status_event(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.post(
        "/api/shipments/ship-1/events",
        json={"status": "delivered", "notes": "Got it"},
        headers=headers,
    )

    assert response.status_code == 403


def test_an_empty_event_is_rejected(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["shipment_rows"] = [shipment_row()]

    response = client.post("/api/shipments/ship-1/events", json={}, headers=headers)

    assert response.status_code == 400
    assert "needs a status, a location or a note" in response.get_json()["error"]


# --- Lost and damaged boxes (SHP-008/009) ------------------------------------


@pytest.mark.parametrize(
    "payload,expected",
    [
        (
            {
                "problem_type": "melted",
                "description": "Warm",
                "shipping_vendor_id": "vendor-1",
                "cost": 10,
            },
            "Problem type must be 'lost' or 'damaged'",
        ),
        (
            {
                "problem_type": "lost",
                "shipping_vendor_id": "vendor-1",
                "cost": 10,
            },
            "Description is required",
        ),
        (
            {"problem_type": "lost", "description": "Gone", "cost": 10},
            "Shipping vendor is required",
        ),
        (
            {
                "problem_type": "lost",
                "description": "Gone",
                "shipping_vendor_id": "vendor-1",
                "cost": -5,
            },
            "Cost must be a number of zero or more",
        ),
    ],
    ids=["bad-type", "no-description", "no-vendor", "negative-cost"],
)
def test_loss_damage_rejects_an_incomplete_payload(
    client, auth, fake_db, payload, expected
):
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments/ship-1/loss-damage", json=payload, headers=headers
    )

    assert response.status_code == 400
    assert expected in response.get_json()["error"]


def test_loss_damage_stores_the_problem_vendor_and_cost(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments/ship-1/loss-damage",
        json={
            "problem_type": "damaged",
            "description": "Crushed pallet",
            "shipping_vendor_id": "vendor-1",
            "cost": 120,
            "shipment_box_id": "box-1",
        },
        headers=headers,
    )

    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["problem_type"] == "damaged"
    assert data["description"] == "Crushed pallet"
    assert data["shipping_vendor_name"] == "Polar Parcel"
    assert data["cost"] == 120.0


def test_loss_damage_generates_a_linked_trouble_ticket(client, auth, fake_db):
    """SHP-009: a trouble ticket is created for each lost/damaged shipment."""
    headers = auth(role="admin")

    response = client.post(
        "/api/shipments/ship-1/loss-damage",
        json={
            "problem_type": "lost",
            "description": "Box never arrived",
            "shipping_vendor_id": "vendor-1",
            "cost": 80,
        },
        headers=headers,
    )

    assert response.status_code == 201

    executed = transaction_sql(fake_db)
    assert any("insert into shipment_loss_damage" in sql for sql in executed)
    assert any("insert into trouble_tickets" in sql for sql in executed)

    # The ticket id is written back onto the loss/damage record.
    assert any(
        "update shipment_loss_damage" in sql and "ticket_id" in sql
        for sql in executed
    )

    assert response.get_json()["data"]["ticket_id"] == "ticket-1"


def test_loss_damage_rejects_a_vendor_from_another_organization(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["vendor_row"] = None

    response = client.post(
        "/api/shipments/ship-1/loss-damage",
        json={
            "problem_type": "lost",
            "description": "Gone",
            "shipping_vendor_id": "vendor-other",
            "cost": 10,
        },
        headers=headers,
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Shipping vendor not found"


def test_the_shipment_detail_includes_loss_damage_records(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["shipment_rows"] = [shipment_row()]
    fake_db["loss_damage_rows"] = [loss_damage_row()]

    response = client.get("/api/shipments/ship-1", headers=headers)

    assert response.status_code == 200
    records = response.get_json()["data"]["loss_damage"]
    assert records[0]["problem_type"] == "damaged"
    assert records[0]["ticket_id"] == "ticket-1"


# --- The database-unreachable path ---------------------------------------------


def test_shipment_routes_report_an_unavailable_database(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get("/api/shipments", headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
