"""C5 checks against a throwaway PostgreSQL database with full request handling."""

import os
import re
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

import auth_store

DB_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DB_URL, reason="set TEST_DATABASE_URL for C5 database checks")
DB_DIR = Path(__file__).resolve().parents[1] / "db"


@pytest.fixture
def tickets_db(monkeypatch):
    name = conninfo_to_dict(DB_URL).get("dbname", "")
    if not re.fullmatch(r"ice_track_.*_test", name):
        pytest.fail("C5 tests require a scratch database named ice_track_.*_test")
    monkeypatch.setenv("DATABASE_URL", DB_URL)
    with psycopg.connect(DB_URL, autocommit=True, row_factory=dict_row) as conn:
        conn.execute("drop schema if exists public cascade")
        conn.execute("create schema public")
        for migration in sorted((DB_DIR / "init").glob("*.sql")):
            conn.execute(migration.read_text(), prepare=False)
        yield conn


def _insert(conn, statement, params=()):
    return str(conn.execute(statement + " returning id", params).fetchone()["id"])


@pytest.fixture
def actors(tickets_db, monkeypatch):
    conn = tickets_db
    alpha = _insert(conn, "insert into organizations(name) values ('Alpha')")
    beta = _insert(conn, "insert into organizations(name) values ('Beta')")
    stack = {}
    for identifier, org, role, name in (
        ("admin", alpha, "admin", "Avery Operator"),
        ("member", alpha, "member", "Casey Member"),
        ("outsider", beta, "admin", "Other Operator"),
    ):
        email = f"{identifier}@example.test"
        user_id = _insert(conn, "insert into users(email, password_hash) values (%s, 'unused')", (email,))
        conn.execute(
            "insert into profiles(id, org_id, role, full_name) values (%s, %s, %s, %s)",
            (user_id, org, role, name),
        )
        stack[identifier] = {"user_id": user_id, "email": email, "revoked": False}
    monkeypatch.setattr(auth_store, "resolve_token", stack.get)
    return {
        "org": alpha,
        "other_org": beta,
        "admin_id": stack["admin"]["user_id"],
        **{identifier: {"Authorization": f"Bearer {identifier}"} for identifier in stack},
    }


def _customer(conn, org, name="Morgan Customer"):
    return _insert(conn, "insert into customers(org_id, name) values (%s, %s)", (org, name))


def _data(response, status=200):
    assert response.status_code == status, response.get_data(as_text=True)
    return response.get_json()["data"]


def test_manual_reporters_lifecycle_filters_and_organization_boundaries(client, tickets_db, actors):
    org = actors["org"]
    admin = actors["admin"]
    member = actors["member"]
    outsider = actors["outsider"]
    customer = _customer(tickets_db, org)
    outside_customer = _customer(tickets_db, actors["other_org"], "Private Customer")
    url = "/api/trouble-tickets"
    base = {
        "title": "Order quality",
        "description": "Product arrived thawed",
        "problem_type": "Quality",
        "reported_on": "2026-11-28",
        "detected_on": "2026-11-27",
    }
    assert client.post(url, json={**base, "reporter_kind": "customer"}, headers=admin).status_code == 400
    assert client.post(url, json={**base, "customer_id": outside_customer}, headers=admin).status_code == 404
    internal = _data(client.post(url, json=base, headers=member), 201)
    assert internal["reporter_name"] == "Casey Member"
    assert internal["reporter_kind"] == "internal"
    customer_report = _data(client.post(
        url, json={**base, "reporter_kind": "customer", "customer_id": customer}, headers=admin,
    ), 201)
    assert customer_report["reporter_name"] == "Morgan Customer"
    assert customer_report["created_by"] == actors["admin_id"]
    assert customer_report["detected_on"] == "2026-11-27"
    detail = f"{url}/{customer_report['id']}"
    assert client.get(detail, headers=outsider).status_code == 404
    assert client.delete(detail, headers=outsider).status_code == 404
    assert client.patch(detail, json={"title": "Cross-user edit"}, headers=member).status_code == 403
    mine = f"{url}/{internal['id']}"
    assert client.patch(mine, json={"status": "in_progress"}, headers=member).status_code == 403
    assert _data(client.patch(mine, json={"description": "Updated report"}, headers=member))["description"] == "Updated report"
    corrected = _data(client.patch(mine, json={"reporter_kind": "customer", "customer_id": customer}, headers=member))
    assert corrected["reporter_name"] == "Morgan Customer"
    corrected = _data(client.patch(mine, json={"reporter_kind": "internal", "customer_id": None}, headers=member))
    assert corrected["reporter_name"] == "Casey Member"
    assert _data(client.patch(detail, json={"status": "in_progress"}, headers=admin))["status"] == "in_progress"
    assert client.patch(detail, json={"status": "closed"}, headers=admin).status_code == 400
    closed = _data(client.patch(
        detail,
        json={"status": "closed", "resolution": "Replaced product", "resolved_on": "2026-12-01"},
        headers=admin,
    ))
    assert closed["resolved_at"] == "2026-12-01T00:00:00+00:00"
    for query in (
        {"customer": "morgan"},
        {"status": "closed"},
        {"resolved_on": "2026-12-01"},
        {"resolved_from": "2026-12-01", "resolved_to": "2026-12-01"},
    ):
        assert [row["id"] for row in _data(client.get(url, query_string=query, headers=admin))] == [closed["id"]]
    for query in ({"problem_type": "quality"}, {"reported_on": "2026-11-28"}):
        assert len(_data(client.get(url, query_string=query, headers=admin))) == 2
    assert _data(client.get(url, query_string={"reported_to": "2026-11-27"}, headers=admin)) == []
    assert _data(client.get(url, headers=outsider)) == []
    tickets_db.execute("delete from customers where id = %s", (customer,))
    assert _data(client.get(detail, headers=admin))["reporter_name"] == "Morgan Customer"
    assert _data(client.patch(detail, json={"status": "open"}, headers=admin))["resolved_at"] is None
    assert client.delete(detail, headers=admin).status_code == 204
    assert client.get(detail, headers=admin).status_code == 404


def test_problem_guide_maintenance_and_legacy_status(client, tickets_db, actors):
    admin = actors["admin"]
    member = actors["member"]
    problems = "/api/ticket-problems"
    tickets = "/api/trouble-tickets"
    name = {"name": "Freezer failure"}
    assert client.post(problems, json=name, headers=member).status_code == 403
    problem = _data(client.post(problems, json=name, headers=admin), 201)
    resource = f"{problems}/{problem['id']}"
    actions = f"{resource}/actions"
    assert client.post(actions, json={"action": "Inspect temperature"}, headers=actors["outsider"]).status_code == 404
    action = _data(client.post(actions, json={"action": "Inspect temperature"}, headers=admin), 201)
    action_path = f"{actions}/{action['id']}"
    _data(client.patch(action_path, json={"action": "Check temperature log"}, headers=admin))
    assert _data(client.get(problems, headers=member))[0]["actions"][0]["action"] == "Check temperature log"
    report = _data(client.post(tickets, json={
        "title": "Freezer 2",
        "description": "Warm",
        "typical_problem_id": problem["id"],
    }, headers=member), 201)
    assert report["problem_type"] == name["name"]
    _data(client.patch(resource, json={"name": "Freezer temperature"}, headers=admin))
    assert client.delete(action_path, headers=admin).status_code == 204
    assert client.delete(resource, headers=admin).status_code == 204
    tickets_db.execute("update trouble_tickets set status = 'resolved' where id = %s", (report["id"],))
    legacy = _data(client.get(tickets, query_string={"status": "closed"}, headers=admin))[0]
    assert legacy["typical_problem_id"] is None
    assert legacy["problem_type"] == name["name"]
    assert legacy["status"] == "closed"


def test_module_reports_store_source_links_and_removal_is_atomic(client, tickets_db, actors):
    conn = tickets_db
    admin = actors["admin"]
    org = actors["org"]
    customer = _customer(conn, org)
    flavor = _insert(conn, "insert into product_flavors(name) values ('Vanilla')")
    size = _insert(conn, "insert into container_sizes(name) values ('Case')")
    item = _insert(conn, """
        insert into inventory_items(sku, name, flavor_id, container_size_id, quantity_on_hand)
        values ('SKU-1', 'Vanilla case', %s, %s, 6)
    """, (flavor, size))
    order = _insert(conn, "insert into orders(org_id, customer_id) values (%s, %s)", (org, customer))
    shipment = _insert(conn, "insert into shipments(org_id, order_id) values (%s, %s)", (org, order))
    region = _insert(conn, "insert into regions(name) values ('C5 Test region')")
    vendor = _insert(conn, """
        insert into shipping_vendors(org_id, region_id, name, shipping_type)
        values (%s, %s, 'Vendor', 'frozen')
    """, (org, region))
    ticket_url = "/api/trouble-tickets"
    shortage = {"customer_id": customer, "lines": [{"inventory_item_id": item, "quantity": 8}]}
    checked = _data(client.post("/api/orders/availability", json=shortage, headers=admin))
    assert checked[0]["sufficient"] is False
    enough_stock = {**shortage, "lines": [{"inventory_item_id": item, "quantity": 1}]}
    assert client.post("/api/orders/shortage-ticket", json=enough_stock, headers=admin).status_code == 409
    assert _data(client.get(ticket_url, headers=admin)) == []
    requested = _data(client.post("/api/orders/shortage-ticket", json=shortage, headers=actors["member"]), 201)
    stored = _data(client.get(f"{ticket_url}/{requested['id']}", headers=admin))
    assert (stored["source_module"], stored["customer_id"], stored["shortage_lines"]) == ("order_entry", customer, shortage["lines"])

    incident = _data(client.post(f"/api/shipments/{shipment}/loss-damage", json={
        "problem_type": "lost",
        "description": "Vendor lost the shipment",
        "shipping_vendor_id": vendor,
        "cost": 25,
    }, headers=admin), 201)
    stored = _data(client.get(f"{ticket_url}/{incident['ticket_id']}", headers=admin))
    assert (stored["source_module"], stored["shipment_id"], stored["shipment_incident_id"]) == ("shipment_tracking", shipment, incident["id"])
    assert stored["customer_id"] == customer

    removal_url = f"/api/inventory/{item}/removals"
    payload = {"quantity": 2, "disposition": "defective"}
    assert client.post(removal_url, json=payload, headers=actors["member"]).status_code == 403
    for disposition in ("defective", "spoilage"):
        removed = _data(client.post(removal_url, json={**payload, "disposition": disposition}, headers=admin), 201)
        stored = _data(client.get(f"{ticket_url}/{removed['ticket_id']}", headers=admin))
        assert (stored["source_module"], stored["inventory_movement_id"], stored["inventory_item_id"]) == ("inventory", removed["movement_id"], item)
        assert stored["reporter_name"] == "Avery Operator"
    assert client.post(removal_url, json={**payload, "quantity": 9}, headers=admin).status_code == 409
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("select public.apply_inventory_movement(%s, 'adjustment', -1, 'defective')", (item,))
    assert conn.execute("select quantity_on_hand from inventory_items where id = %s", (item,)).fetchone()["quantity_on_hand"] == 2
    assert conn.execute("select count(*) from inventory_movements").fetchone()["count"] == 2
    assert len(_data(client.get(ticket_url, headers=admin))) == 4

    rollback = DB_DIR / "down" / "05_20261202_c5_trouble_tickets.down.sql"
    conn.execute(rollback.read_text(), prepare=False)
    assert conn.execute("select count(*) from trouble_tickets").fetchone()["count"] == 4
    migration = DB_DIR / "init" / "05_20261202_c5_trouble_tickets.sql"
    conn.execute(migration.read_text(), prepare=False)
    assert conn.execute(
        "select source_module from trouble_tickets where id = %s", (incident["ticket_id"],)
    ).fetchone()["source_module"] == "shipment_tracking"
