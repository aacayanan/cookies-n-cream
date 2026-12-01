"""Tests for POST /api/logout and server-side session revocation."""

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
def sign_out_calls(monkeypatch):
    """Mock Supabase client recording sign_out/get_user calls."""
    calls = {"sign_out": [], "get_user": []}

    def get_user(token):
        calls["get_user"].append(token)
        return SimpleNamespace(user=fake_user)

    def sign_out(token):
        calls["sign_out"].append(token)

    auth = SimpleNamespace(get_user=get_user, sign_out=sign_out)
    client_mock = SimpleNamespace(
        auth=auth,
        table=lambda name: SimpleNamespace(
            select=lambda cols: SimpleNamespace(
                execute=lambda: SimpleNamespace(data=[])
            )
        ),
    )
    monkeypatch.setattr(app_module, "get_supabase_client", lambda: client_mock)
    return calls


@pytest.fixture(autouse=True)
def fresh_session_state():
    """Each test starts with empty in-memory session state."""
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()
    yield
    app_module.last_activity.clear()
    app_module.revoked_tokens.clear()


# --- /api/logout requires authentication --------------------------------------


def test_logout_requires_bearer(client, sign_out_calls):
    response = client.post("/api/logout")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


def test_logout_rejects_malformed_header(client, sign_out_calls):
    response = client.post(
        "/api/logout", headers={"Authorization": "token-without-scheme"}
    )

    assert response.status_code == 401


# --- Logout revokes the session server-side -----------------------------------


def test_logout_calls_supabase_sign_out_and_returns_204(
    client, sign_out_calls
):
    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 204
    assert sign_out_calls["sign_out"] == ["good-token"]


def test_protected_endpoint_fails_after_logout(client, sign_out_calls):
    headers = {"Authorization": "Bearer good-token"}
    assert client.get("/api/inventory", headers=headers).status_code == 200

    logout = client.post("/api/logout", headers=headers)
    assert logout.status_code == 204

    after = client.get("/api/inventory", headers=headers)
    assert after.status_code == 401
    assert after.get_json()["error"] == "Session expired"


def test_logout_still_204_when_supabase_unconfigured(client, monkeypatch):
    monkeypatch.setattr(app_module, "get_supabase_client", lambda: None)

    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 204
    assert "good-token" in app_module.revoked_tokens


def test_logout_still_204_when_supabase_errors(client, monkeypatch):
    from supabase import AuthApiError

    def get_user(token):
        raise AuthApiError("boom", 500, "internal")

    def sign_out(token):
        raise AuthApiError("boom", 500, "internal")

    client_mock = SimpleNamespace(
        auth=SimpleNamespace(get_user=get_user, sign_out=sign_out)
    )
    monkeypatch.setattr(app_module, "get_supabase_client", lambda: client_mock)

    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 204
    assert "good-token" in app_module.revoked_tokens


def test_logout_clears_idle_activity_entry(client, sign_out_calls):
    app_module.last_activity["u-1"] = app_module.now()

    client.post("/api/logout", headers={"Authorization": "Bearer good-token"})

    assert "u-1" not in app_module.last_activity
