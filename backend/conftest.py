"""Shared test fixtures: offline fakes for the Postgres seam.

Puts the backend root on sys.path so tests can `import app` without the
package being installed. The fake_db fixture replaces db.query and
db.transaction with a tiny SQL-keyword router — the suite never touches a
real database or the network.
"""

import os
import sys
from contextlib import contextmanager

import psycopg
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402
import db as db_module  # noqa: E402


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
        "customer_rows": [],  # rows returned for `from customers` selects
        "customer_address_rows": [],  # rows returned for `from customer_addresses`
        "help_rows": [],  # rows returned for any help_content statement
        "value_list_rows": [],  # rows returned for any value_list_items query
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
        "fetchone_queue": [],  # overrides, consumed first by fetchone()
        "transaction_executes": [],
        "unique_violation_on_insert_users": False,
        "execute_raise": None,  # exception to raise from execute()
        "execute_raise_on": None,  # SQL substring that triggers it
        "transaction_raise": None,
        "last_cursor_sql": None,
    }

    def fake_query(sql, params=()):
        state["query_calls"].append((sql, params))
        if state["raise_on_query"] is not None:
            raise state["raise_on_query"]
        lowered = sql.lower()
        query_raise_on = state["query_raise_on"]
        if query_raise_on is not None and query_raise_on.lower() in lowered:
            raise state["query_raise"]
        if "help_content" in lowered:
            return state["help_rows"]
        if "value_list_items" in lowered:
            return state["value_list_rows"]
        if "from users" in lowered:
            return state["user_rows"]
        if "from profiles" in lowered:
            return state["profile_rows"]
        if "from invitations" in lowered:
            return state["invitation_rows"]
        if "from inventory_items" in lowered:
            return state["inventory_rows"]
        if "from customer_addresses" in lowered:
            return state["customer_address_rows"]
        if "from customers" in lowered:
            return state["customer_rows"]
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
            return dict(state["new_user"])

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
