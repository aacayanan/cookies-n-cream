"""Tests for the idle session timeout (GEN-008, DEC-004).

Uses a monkeypatched clock so inactivity intervals are controlled exactly.
"""

from types import SimpleNamespace

import pytest

import app as app_module

fake_user = SimpleNamespace(id="u-1", email="user@example.com")


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def mock_supabase(monkeypatch):
    auth = SimpleNamespace(get_user=lambda token: SimpleNamespace(user=fake_user))
    client_mock = SimpleNamespace(
        auth=auth,
        table=lambda name: SimpleNamespace(
            select=lambda cols: SimpleNamespace(
                execute=lambda: SimpleNamespace(data=[])
            )
        ),
    )
    monkeypatch.setattr(app_module, "get_supabase_client", lambda: client_mock)
    return auth


@pytest.fixture(autouse=True)
def fresh_session_state():
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()
    yield
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()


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
    client, mock_supabase, clock
):
    # No /api/login happened (e.g. backend restart) — must not force logout.
    response = _get_inventory(client)

    assert response.status_code == 200
    assert app_module.last_activity["u-1"] == clock.get()


def test_idle_beyond_timeout_returns_session_expired(
    client, mock_supabase, clock
):
    assert _get_inventory(client).status_code == 200

    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS + 1)
    response = _get_inventory(client)

    assert response.status_code == 401
    assert (
        response.get_json()["error"] == "Session expired due to inactivity"
    )


def test_request_resets_idle_timer(client, mock_supabase, clock):
    assert _get_inventory(client).status_code == 200

    # Almost the whole idle window passes, then activity resets the timer...
    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS - 10)
    assert _get_inventory(client).status_code == 200

    # ...so a request past the original deadline is still valid.
    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS - 5)
    response = _get_inventory(client)

    assert response.status_code == 200


def test_idle_within_timeout_still_allowed(client, mock_supabase, clock):
    assert _get_inventory(client).status_code == 200

    clock.advance(app_module.SESSION_IDLE_TIMEOUT_SECONDS)
    response = _get_inventory(client)

    # Boundary: exactly the timeout is not yet idle (comparison is strict >).
    assert response.status_code == 200


def test_login_seeds_activity(client, mock_supabase, clock, monkeypatch):
    def sign_in_with_password(_credentials):
        return SimpleNamespace(
            user=fake_user,
            session=SimpleNamespace(
                access_token="tok",
                refresh_token="r",
                expires_at=2000,
                token_type="bearer",
            ),
        )

    mock_supabase.sign_in_with_password = sign_in_with_password

    response = client.post(
        "/api/login", json={"email": "user@example.com", "password": "pw"}
    )

    assert response.status_code == 200
    assert app_module.last_activity["u-1"] == clock.get()
