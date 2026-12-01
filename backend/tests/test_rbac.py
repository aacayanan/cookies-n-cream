"""Tests for role-based access control (GEN-005, DEC-002 matrix).

Proves the server enforces roles per request: admin-only operations reject
members with 403, deactivated accounts are barred on their next request,
and unknown or missing roles are denied by default.
"""

import app as app_module


def _create_invitation(client, headers):
    return client.post(
        "/api/invitations", json={"email": "jane@example.com"}, headers=headers
    )


#--- Admin-only operations -----------------------------------------------------


def test_member_cannot_create_invitations(client, auth, fake_db):
    headers = auth(role="member")

    response = _create_invitation(client, headers)

    assert response.status_code == 403
    assert (
        response.get_json()["error"]
        == "You do not have permission to perform this action"
    )
    # The request never reached the view: nothing was written.
    assert fake_db["transaction_executes"] == []


def test_admin_passes_role_check(client, auth):
    headers = auth(role="admin")

    # An empty payload reaches the view and fails its own validation (400),
    # proving the role check itself passed.
    response = client.post("/api/invitations", json={}, headers=headers)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Email is required"


def test_unauthenticated_request_rejected_before_role_check(client, monkeypatch):
    monkeypatch.setattr(app_module.auth_store, "resolve_token", lambda token: None)

    response = _create_invitation(client, {"Authorization": "Bearer whatever"})

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid or expired token"


def test_unknown_role_is_denied_by_default(client, auth):
    headers = auth(role="superuser")  # not a valid user_role value

    response = _create_invitation(client, headers)

    assert response.status_code == 403


#--- Account state enforced per request ------------------------------------------


def test_deactivated_account_is_barred_on_next_request(client, auth):
    headers = auth(is_active=False)

    response = client.get("/api/inventory", headers=headers)

    assert response.status_code == 403
    assert response.get_json()["error"] == "Account is deactivated"
    # A barred request must not feed the idle timer.
    assert "u-1" not in app_module.last_activity


def test_deactivated_account_does_not_reset_idle_timer(client, auth):
    headers = auth(is_active=False)
    app_module.last_activity["u-1"] = 1000.0

    client.get("/api/inventory", headers=headers)

    assert app_module.last_activity["u-1"] == 1000.0


def test_missing_profile_row_is_denied_by_default(client, fake_db, monkeypatch):
    monkeypatch.setattr(
        app_module.auth_store,
        "resolve_token",
        lambda token: {"user_id": "u-1", "email": "user@example.com", "revoked": False},
    )
    fake_db["profile_rows"] = []  # no profile row for this user

    response = client.get(
        "/api/inventory", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Account is not configured"


#--- Matrix: inventory is readable by every role ---------------------------------


def test_inventory_readable_by_member(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["inventory_rows"] = []

    assert client.get("/api/inventory", headers=headers).status_code == 200


def test_inventory_readable_by_admin(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["inventory_rows"] = []

    assert client.get("/api/inventory", headers=headers).status_code == 200
