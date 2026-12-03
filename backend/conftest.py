"""Shared test fixtures: offline fakes for the Postgres seam.

Puts the backend root on sys.path so tests can `import app` without the
package being installed. The fake_db fixture replaces db.query and
db.transaction with a tiny SQL-keyword router — the suite never touches a
real database or the network.
"""

import os
import re
import sys
from contextlib import contextmanager

import psycopg
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402
import db as db_module  # noqa: E402

# The primary table of a statement: the first `from <table>` outside any
# parentheses. A subquery in the select list names its own table, but the
# statement is still about the outer one.
_PRIMARY_TABLE_RE = re.compile(r"\bfrom\s+([a-z_][a-z0-9_]*)")


def _primary_table(sql):
    """The table a statement reads from, ignoring any subquery."""
    depth = 0
    for match in _PRIMARY_TABLE_RE.finditer(sql):
        # Recount the nesting depth at the match: a `from` inside
        # parentheses belongs to a subquery.
        depth = sql.count("(", 0, match.start()) - sql.count(")", 0, match.start())
        if depth == 0:
            return match.group(1)
    return ""


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def fresh_session_state():
    """Each test starts with empty in-memory session state."""
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()
    yield
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()


@pytest.fixture()
def fake_db(monkeypatch):
    """Offline fake for the db seam, keyed on the SQL's target table."""
    state = {
        "query_calls": [],
        "user_rows": [],  # rows returned for `from users` selects
        "profile_rows": [],  # rows returned for `from profiles` selects
        "invitation_rows": [],  # rows returned for `from invitations` selects
        "inventory_rows": [],  # rows returned for `from inventory_items`
        "flavor_rows": [],  # rows returned for `from product_flavors`
        "customer_rows": [],  # rows returned for `from customers` selects
        "customer_address_rows": [],  # rows returned for `from customer_addresses`
        "shipment_rows": [],  # rows returned for `from shipments` selects
        "shipment_event_rows": [],  # rows returned for `from shipment_events`
        "shipment_box_rows": [],  # rows returned for `from shipment_boxes`
        "shipment_box_item_rows": [],  # `from shipment_box_items` selects
        "loss_damage_rows": [],  # rows returned for `from shipment_loss_damage`
        "region_rows": [],  # rows returned for `from regions` selects
        "method_rows": [],  # rows returned for `from shipping_methods`
        "vendor_rows": [],  # rows returned for `from shipping_vendors`
        "rate_rows": [],  # rows returned for `from shipping_rates`
        "order_rows": [],  # rows returned for `from orders` selects
        "order_item_rows": [
            # the order line a box ships by default
            {
                "id": "oi-1",
                "order_id": "order-1",
                "inventory_item_id": "inv-1",
                "quantity": 10,
                "unit_price": 100.0,
                "already_shipped": 0,
            }
        ],  # rows returned for `from order_items` selects
        "inventory_reservation_rows": [],  # `from inventory_reservations`
        "order_payment_rows": [],  # `from order_payments` selects
        "planned_receipt_rows": [],  # `from planned_receipts` selects
        "new_order": {"id": "order-new", "order_number": 100},
        "new_order_item": {"id": "oi-new", "quantity": 2, "unit_price": 100.0},
        "new_reservation": {"id": "res-new"},
        "new_payment": {"id": "pay-new", "received_on": "2026-12-02"},
        "updated_order": {"id": "order-new"},
        "customer_lookup_row": {"id": "cust-1", "name": "Creamery", "status": "ok"},
        "shipping_address_row": {"address_line_1": "1 Main St"},
        "eta_row": {"expected_date": "2026-12-10"},
        "available_row": {"quantity_available": 5},
        "latest_payment_row": {"latest": "2026-12-02"},
        "movement_rows": [],  # rows returned for `from inventory_movements` (C6)
        "validation_setting_rows": [],  # rows returned for `from validation_settings` (C6)
        "ticket_rows": [],  # rows returned for `from trouble_tickets` (C6 reports)
        "ticket_history_rows": [],  # rows returned for `from ticket_status_history` (C6)
        "help_rows": [],  # rows returned for help_content statements (C6)
        "value_list_rows": [],  # rows returned for `from value_list_items` (C6)
        "raise_on_query": None,  # exception to raise from query()
        "query_raise": None,  # exception to raise for matching SQL only
        "query_raise_on": None,  # SQL substring that triggers query_raise
        "new_user": {"id": "new-1", "email": "jane@example.com"},
        "new_customer": {
            "id": "cust-1",
            "name": "Test Customer",
            "email": None,
            "phone": None,
            "status": "ok",
            "notes": None,
            "created_at": "2026-12-02T00:00:00+00:00",
            "updated_at": "2026-12-02T00:00:00+00:00",
        },
        "deleted_customer": {"id": "cust-1"},
        "new_shipment": {"id": "ship-1"},
        "new_box": {"id": "box-1"},
        "new_event": {
            "id": "event-1",
            "status": "packed",
            "location": None,
            "notes": "Shipment created",
            "occurred_at": "2026-12-02T00:00:00+00:00",
            "created_by": "u-1",
        },
        "new_ticket": {"id": "ticket-1", "ticket_number": 101},
        "new_loss_damage": {
            "id": "loss-1",
            "shipment_id": "ship-1",
            "shipment_box_id": "box-1",
            "problem_type": "damaged",
            "description": "Crushed pallet",
            "shipping_vendor_id": "vendor-1",
            "cost": 120.0,
            "ticket_id": None,
            "reported_at": "2026-12-02T00:00:00+00:00",
        },
        # Rows the shipment routes look up inside their transaction.
        "order_row": {
            "id": "order-1",
            "customer_id": "cust-1",
            "order_number": 42,
            "address_id": "addr-1",
            "address_line_1": "1200 Harbor Blvd",
            "address_line_2": None,
            "city": "Seattle",
            "state": "WA",
            "postal_code": "98104",
            "region_id": "region-1",
        },
        "shipment_row": {
            "id": "ship-1",
            "order_id": "order-1",
            "order_number": 42,
            "customer_name": "Harbor Creamery",
        },
        "pairing_row": {
            "method_id": "method-1",
            "method_type": "frozen",
            "method_region": "region-1",
            "vendor_id": "vendor-1",
            "vendor_type": "frozen",
            "vendor_region": "region-1",
        },
        "rate_row": {"rate": 42.50},
        "reshipment_row": {"id": "ship-original"},
        "vendor_row": {"id": "vendor-1", "name": "Polar Parcel"},
        "fetchone_queue": [],  # overrides, consumed first by fetchone()
        "transaction_executes": [],
        "unique_violation_on_insert_users": False,
        "execute_raise": None,  # exception to raise from execute()
        "execute_raise_on": None,  # SQL substring that triggers it
        "transaction_raise": None,
        "last_cursor_sql": None,
    }

    # Which state key holds each table's rows. A statement is routed to its
    # primary table — the first `from <table>` in the SQL — so a join or a
    # subquery does not change which rows come back. The key is looked up
    # per query, so a test that replaces a list sees the replacement.
    rows_by_table = {
        "users": "user_rows",
        "profiles": "profile_rows",
        "invitations": "invitation_rows",
        "inventory_items": "inventory_rows",
        "product_flavors": "flavor_rows",
        "customer_addresses": "customer_address_rows",
        "customers": "customer_rows",
        "help_content": "help_rows",
        "inventory_movements": "movement_rows",
        "validation_settings": "validation_setting_rows",
        "trouble_tickets": "ticket_rows",
        "ticket_status_history": "ticket_history_rows",
        "value_list_items": "value_list_rows",
        "shipments": "shipment_rows",
        "shipment_events": "shipment_event_rows",
        "shipment_boxes": "shipment_box_rows",
        "shipment_box_items": "shipment_box_item_rows",
        "shipment_loss_damage": "loss_damage_rows",
        "regions": "region_rows",
        "shipping_methods": "method_rows",
        "shipping_vendors": "vendor_rows",
        "shipping_rates": "rate_rows",
        "orders": "order_rows",
        "order_items": "order_item_rows",
        "inventory_reservations": "inventory_reservation_rows",
        "order_payments": "order_payment_rows",
        "planned_receipts": "planned_receipt_rows",
    }
    state["rows_by_table"] = rows_by_table

    def fake_query(sql, params=()):
        state["query_calls"].append((sql, params))
        if state["raise_on_query"] is not None:
            raise state["raise_on_query"]
        lowered = sql.lower()
        query_raise_on = state["query_raise_on"]
        if query_raise_on is not None and query_raise_on.lower() in lowered:
            raise state["query_raise"]
        # Dispatch on the statement's primary table: the first `from <table>`
        # in the query. A later table in a join or a subquery does not change
        # which table the statement is about.
        table = _primary_table(lowered)
        if not table and lowered.lstrip().startswith("insert into help_content"):
            # The help upsert has no `from`; its RETURNING row comes from here.
            table = "help_content"
        key = state["rows_by_table"].get(table)
        if key is not None:
            return state[key]
        return []

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql, params=()):
            state["transaction_executes"].append((sql, params))
            state["last_cursor_sql"] = sql
            lowered = sql.lower()
            raise_on = state["execute_raise_on"]
            if raise_on is not None and raise_on.lower() in lowered:
                raise state["execute_raise"]
            if (
                "insert into users" in lowered
                and state["unique_violation_on_insert_users"]
            ):
                raise psycopg.errors.UniqueViolation("duplicate key value")

        def fetchone(self):
            if state["fetchone_queue"]:
                return state["fetchone_queue"].pop(0)
            lowered = (state["last_cursor_sql"] or "").lower()
            if "insert into customers" in lowered or "update customers" in lowered:
                row = state["new_customer"]
                return dict(row) if row is not None else None
            if "delete from customers" in lowered:
                row = state["deleted_customer"]
                return dict(row) if row is not None else None
            if "insert into shipments" in lowered:
                row = state["new_shipment"]
                return dict(row) if row is not None else None
            if "insert into shipment_boxes" in lowered:
                row = state["new_box"]
                return dict(row) if row is not None else None
            if "insert into shipment_events" in lowered:
                row = state["new_event"]
                return dict(row) if row is not None else None
            if "insert into shipment_loss_damage" in lowered:
                row = state["new_loss_damage"]
                return dict(row) if row is not None else None
            if "insert into trouble_tickets" in lowered:
                row = state["new_ticket"]
                return dict(row) if row is not None else None
            # C3 order-entry lookups and writes.
            if "insert into orders" in lowered:
                row = state["new_order"]
                return dict(row) if row is not None else None
            if "insert into order_items" in lowered:
                row = state["new_order_item"]
                return dict(row) if row is not None else None
            if "insert into inventory_reservations" in lowered:
                row = state["new_reservation"]
                return dict(row) if row is not None else None
            if "insert into order_payments" in lowered:
                row = state["new_payment"]
                return dict(row) if row is not None else None
            if "update orders" in lowered:
                row = state["updated_order"]
                return dict(row) if row is not None else None
            if "update inventory_items" in lowered:
                row = state["available_row"]
                return dict(row) if row is not None else None
            if "select quantity_available from inventory_items" in lowered:
                row = state["available_row"]
                return dict(row) if row is not None else None
            if "select id from orders" in lowered:
                row = state["order_row"]
                return dict(row) if row is not None else None
            if "from customers c" in lowered:
                row = state["customer_lookup_row"]
                return dict(row) if row is not None else None
            if "from customer_addresses" in lowered:
                row = state["shipping_address_row"]
                return dict(row) if row is not None else None
            if "from planned_receipts" in lowered:
                row = state["eta_row"]
                return dict(row) if row is not None else None
            if "select max(received_on)" in lowered:
                row = state["latest_payment_row"]
                return dict(row) if row is not None else None
            # Lookups the shipment routes run inside their transaction. Each
            # is dispatched on the statement, so a test seeds the row it
            # cares about rather than a positional queue.
            if "from orders o" in lowered:
                row = state["order_row"]
                return dict(row) if row is not None else None
            if "from shipping_methods m" in lowered:
                row = state["pairing_row"]
                return dict(row) if row is not None else None
            if "from shipping_rates r" in lowered:
                row = state["rate_row"]
                return dict(row) if row is not None else None
            if "select id from shipments" in lowered:
                row = state["reshipment_row"]
                return dict(row) if row is not None else None
            if "from shipments s" in lowered:
                row = state["shipment_row"]
                return dict(row) if row is not None else None
            if "from shipping_vendors" in lowered:
                row = state["vendor_row"]
                return dict(row) if row is not None else None
            return dict(state["new_user"])

        def fetchall(self):
            """Rows for a select inside a transaction (the order lines)."""
            lowered = (state["last_cursor_sql"] or "").lower()
            if "from order_items" in lowered:
                return state["order_item_rows"]
            if "from inventory_items" in lowered:
                return state["inventory_rows"]
            if "from order_payments" in lowered:
                return state["order_payment_rows"]
            if "from planned_receipts" in lowered:
                return state["planned_receipt_rows"]
            if "from inventory_reservations" in lowered:
                return state["inventory_reservation_rows"]
            if "from shipment_box_items" in lowered:
                return state["shipment_box_item_rows"]
            if "from shipments" in lowered:
                return state["shipment_rows"]
            if "from shipping_methods" in lowered:
                return state["method_rows"]
            if "from shipping_vendors" in lowered:
                return state["vendor_rows"]
            if "from shipping_rates" in lowered:
                return state["rate_rows"]
            if "from regions" in lowered:
                return state["region_rows"]
            return []

    @contextmanager
    def fake_transaction():
        if state["transaction_raise"] is not None:
            raise state["transaction_raise"]
        yield FakeCursor()

    monkeypatch.setattr(db_module, "query", fake_query)
    monkeypatch.setattr(db_module, "transaction", fake_transaction)
    return state


@pytest.fixture()
def fixed_session(monkeypatch):
    """Deterministic session payload from auth_store.create_session."""
    payload = {
        "access_token": "access-token-123",
        "expires_at": 1767225600,
        "token_type": "bearer",
    }
    monkeypatch.setattr(
        app_module.auth_store, "create_session", lambda user_id: dict(payload)
    )
    return payload


@pytest.fixture()
def auth(monkeypatch, fake_db):
    """Make the caller an authenticated user with a configurable profile.

    Returns a factory: auth(role="member", ...) sets up the token seam and
    the profile row, and returns the Authorization header to send.
    """

    def _as(
        role="member",
        org_id="org-1",
        org_name="Dev Org",
        is_active=True,
        user_id="u-1",
        email="user@example.com",
    ):
        monkeypatch.setattr(
            app_module.auth_store,
            "resolve_token",
            lambda token: {
                "user_id": user_id,
                "email": email,
                "revoked": False,
            },
        )
        fake_db["profile_rows"] = [
            {
                "role": role,
                "org_id": org_id,
                "org_name": org_name,
                "is_active": is_active,
            }
        ]
        return {"Authorization": "Bearer good-token"}

    return _as
