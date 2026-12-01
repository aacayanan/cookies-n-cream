"""Tests for the idle session timeout (GEN-008, DEC-004).

Uses a monkeypatched clock so inactivity intervals are controlled exactly.
"""

from types import SimpleNamespace

import pytest

import app as app_module

fake_session = {"user_id": "u-1", "email": "user@example.com", "revoked": False}


@pytest.fixture()
def resolvable_token(monkeypatch, fake_db):
    monkeypatch.setattr(
        app_module.auth_store,
        "resolve_token",
        lambda token: dict(fake_session),
    )
    # login_required loads the profile on every protected request (GEN-005).
    fake_db["profile_rows"] = [
        {
            "role": "member",
            "org_id": "org-1",
            "org_name": "Dev Org",
            "is_active": True,
        }
    ]


@pytest.fixture()
def clock(monkeypatch):
    """Controllable clock: `clock.advance(seconds)` moves app time forward."""
    state = {"time": 1000.0}
    monkeypatch.setattr(app_module, "now", lambda: state["time"])

    def advance(seconds):
        state["time"] += seconds

    return SimpleNamespace(advance=advance, get=lambda: state["time"])


def _get_inventory(client):
    return client.get(
        "/api/inventory", headers={"Authorization": "Bearer good-token"}
    )


def test_missing_activity_entry_is_allowed_and_touched(
    client, fake_db, resolvable_token, clock
):
    # No /api/login happened (e.g. backend restart) — must not force logout.
    fake_db["inventory_rows"] = []

    response = _get_inventory(client)

    assert response.status_code == 200
    assert app_module.last_activity["u-1"] == clock.get()


def test_idle_beyond_timeout_returns_session_expired(
    client, fake_db, resolvable_token, clock
):
    fake_db["inventory_rows"] = []
    assert _get_inventory(client).status_code == 200

    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS + 1)
    response = _get_inventory(client)

    assert response.status_code == 401
    assert (
        response.get_json()["error"] == "Session expired due to inactivity"
    )


def test_request_resets_idle_timer(client, fake_db, resolvable_token, clock):
    fake_db["inventory_rows"] = []
    assert _get_inventory(client).status_code == 200

    # Almost the whole idle window passes, then activity resets the timer...
    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS - 10)
    assert _get_inventory(client).status_code == 200

    # ...so a request past the original deadline is still valid.
    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS - 5)
    response = _get_inventory(client)

    assert response.status_code == 200


def test_idle_within_timeout_still_allowed(
    client, fake_db, resolvable_token, clock
):
    fake_db["inventory_rows"] = []
    assert _get_inventory(client).status_code == 200

    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS)
    response = _get_inventory(client)

    # Boundary: exactly the timeout is not yet idle (comparison is strict >).
    assert response.status_code == 200


def test_login_seeds_activity(client, fake_db, clock, fixed_session):
    fake_db["user_rows"] = [
        {
            "id": "u-1",
            "email": "user@example.com",
            "password_hash": app_module.auth_store.hash_password("pw"),
            "role": "member",
            "org_id": "org-1",
            "org_name": "Dev Org",
            "is_active": True,
        }
    ]

    response = client.post(
        "/api/login", json={"email": "user@example.com", "password": "pw"}
    )

    assert response.status_code == 200
    assert app_module.last_activity["u-1"] == clock.get()
