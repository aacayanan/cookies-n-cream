"""Tests for POST /api/logout and server-side session revocation."""

import pytest

import app as app_module

fake_session = {"user_id": "u-1", "email": "user@example.com", "revoked": False}


@pytest.fixture()
def resolvable_token(monkeypatch, fake_db):
    """Session lookup succeeds for any token, with a usable profile row."""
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
def revocations(monkeypatch):
    """Record auth_store.revoke_token calls."""
    calls = []
    monkeypatch.setattr(
        app_module.auth_store, "revoke_token", lambda token: calls.append(token)
    )
    return calls


@pytest.fixture()
def unresolvable(monkeypatch):
    """Session lookup finds nothing (e.g. token already gone)."""
    monkeypatch.setattr(app_module.auth_store, "resolve_token", lambda token: None)


# --- /api/logout requires authentication --------------------------------------


def test_logout_requires_bearer(client):
    response = client.post("/api/logout")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


def test_logout_rejects_malformed_header(client, revocations):
    response = client.post(
        "/api/logout", headers={"Authorization": "token-without-scheme"}
    )

    assert response.status_code == 401
    assert revocations == []


# --- Logout revokes the session server-side -----------------------------------


def test_logout_revokes_session_and_returns_204(client, resolvable_token, revocations):
    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 204
    assert revocations == ["good-token"]


def test_protected_endpoint_fails_after_logout(
    client, fake_db, resolvable_token, revocations
):
    headers = {"Authorization": "Bearer good-token"}
    fake_db["inventory_rows"] = []
    assert client.get("/api/inventory", headers=headers).status_code == 200

    logout = client.post("/api/logout", headers=headers)
    assert logout.status_code == 204

    after = client.get("/api/inventory", headers=headers)
    assert after.status_code == 401
    assert after.get_json()["error"] == "Session expired"


def test_logout_is_idempotent_even_for_unknown_tokens(client, unresolvable):
    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer stale-token"}
    )

    assert response.status_code == 204
    assert "stale-token" in app_module.revoked_tokens


def test_logout_still_204_when_revocation_errors(
    client, resolvable_token, monkeypatch
):
    def explode(token):
        raise RuntimeError("connection reset")

    monkeypatch.setattr(app_module.auth_store, "revoke_token", explode)

    response = client.post(
        "/api/logout", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 204
    assert "good-token" in app_module.revoked_tokens


def test_logout_clears_idle_activity_entry(
    client, resolvable_token, revocations
):
    app_module.last_activity["u-1"] = app_module.now()

    client.post("/api/logout", headers={"Authorization": "Bearer good-token"})

    assert "u-1" not in app_module.last_activity
