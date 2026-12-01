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
        "raise_on_query": None,  # exception to raise from query()
        "new_user": {"id": "new-1", "email": "jane@example.com"},
        "transaction_executes": [],
        "unique_violation_on_insert_users": False,
        "transaction_raise": None,
    }

    def fake_query(sql, params=()):
        state["query_calls"].append((sql, params))
        if state["raise_on_query"] is not None:
            raise state["raise_on_query"]
        lowered = sql.lower()
        if "from users" in lowered:
            return state["user_rows"]
        if "from profiles" in lowered:
            return state["profile_rows"]
        if "from invitations" in lowered:
            return state["invitation_rows"]
        if "from inventory_items" in lowered:
            return state["inventory_rows"]
        return []

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql, params=()):
            state["transaction_executes"].append((sql, params))
            if (
                "insert into users" in sql.lower()
                and state["unique_violation_on_insert_users"]
            ):
                raise psycopg.errors.UniqueViolation("duplicate key value")

        def fetchone(self):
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
