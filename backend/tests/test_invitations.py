"""Tests for the invitation flow (DEC-003 core, implemented in B1).

Covers creation by an org admin (token stored hashed, single-use, 7-day
expiry), the accept endpoint creating the account with the invited role and
organization, and every failure mode along the way.
"""

from datetime import datetime, timedelta, timezone

import app as app_module
import auth_store

NOW = datetime.now(timezone.utc)

valid_create = {"email": "jane@example.com", "role": "member"}

future_invitation = {
    "id": "inv-1",
    "org_id": "org-1",
    "email": "jane@example.com",
    "role": "member",
    "expires_at": NOW + timedelta(days=7),
    "accepted_at": None,
    "org_name": "Dev Org",
}


def _create(client, headers, payload=None):
    return client.post(
        "/api/invitations",
        json=payload if payload is not None else valid_create,
        headers=headers,
    )


def _accept(client, token="some-token", payload=None):
    return client.post(
        f"/api/invitations/{token}/accept",
        json=payload
        if payload is not None
        else {"full_name": "Jane Doe", "password": "super-secret-1"},
    )


#--- Creating invitations (admin only) -------------------------------------------


def test_admin_creates_invitation_with_hashed_token(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["new_user"] = {
        "id": "inv-1",
        "email": "jane@example.com",
        "role": "member",
        "expires_at": NOW + timedelta(days=7),
    }

    response = _create(client, headers)

    body = response.get_json()
    assert response.status_code == 201
    assert body["message"] == "Invitation created"
    assert body["invitation"]["email"] == "jane@example.com"
    assert body["invitation"]["role"] == "member"

    # The invite URL carries the raw token; only its hash is stored.
    raw_token = body["invite_url"].split("token=")[1]
    inserts = [
        params
        for sql, params in fake_db["transaction_executes"]
        if "insert into invitations" in sql.lower()
    ]
    assert inserts, "invitation insert must run in a transaction"
    org_id, email, role, token_hash, expires_at, invited_by = inserts[0]
    assert org_id == "org-1"  # the caller's own org, never client-supplied
    assert email == "jane@example.com"
    assert role == "member"
    assert token_hash == auth_store.hash_token(raw_token)
    assert token_hash != raw_token
    assert expires_at > NOW + timedelta(days=6)


def test_member_cannot_create_invitation(client, auth):
    headers = auth(role="member")

    assert _create(client, headers).status_code == 403


def test_unauthenticated_cannot_create_invitation(client):
    response = client.post("/api/invitations", json=valid_create)

    assert response.status_code == 401


def test_create_rejects_blank_email(client, auth):
    headers = auth(role="admin")

    response = _create(client, headers, {"email": "   ", "role": "member"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "Email is required"


def test_create_rejects_unknown_role(client, auth):
    headers = auth(role="admin")

    response = _create(client, headers, {"email": "jane@example.com", "role": "owner"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "Role must be 'member' or 'admin'"


def test_create_rejects_duplicate_pending_invitation(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["invitation_rows"] = [dict(future_invitation)]

    response = _create(client, headers)

    assert response.status_code == 409
    assert response.get_json()["error"] == "An invitation for that email is already pending"


#--- Listing invitations (admin only) -------------------------------------------


def test_admin_lists_own_org_invitations(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["invitation_rows"] = [
        {
            "id": "inv-1",
            "email": "jane@example.com",
            "role": "member",
            "expires_at": NOW + timedelta(days=7),
            "accepted_at": None,
            "created_at": NOW,
        }
    ]

    response = client.get("/api/invitations", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert len(data) == 1
    assert data[0]["email"] == "jane@example.com"
    assert data[0]["accepted_at"] is None


def test_member_cannot_list_invitations(client, auth):
    headers = auth(role="member")

    assert client.get("/api/invitations", headers=headers).status_code == 403


#--- Accepting invitations --------------------------------------------------------


def test_accept_creates_account_with_invited_role_and_org(
    client, fake_db, fixed_session
):
    fake_db["invitation_rows"] = [dict(future_invitation)]
    fake_db["new_user"] = {"id": "new-1", "email": "jane@example.com"}

    response = _accept(client, token="raw-token")

    body = response.get_json()
    assert response.status_code == 201
    assert body["message"] == "Account created"
    assert body["user"]["email"] == "jane@example.com"
    assert body["user"]["role"] == "member"
    assert body["user"]["org"] == {"id": "org-1", "name": "Dev Org"}
    assert body["session"] == dict(fixed_session)

    # The profile carries the invited role and org; the invitation is
    # consumed in the same transaction.
    sqls = [sql.lower() for sql, _ in fake_db["transaction_executes"]]
    assert any("insert into profiles" in sql for sql in sqls)
    profile_params = [
        params
        for sql, params in fake_db["transaction_executes"]
        if "insert into profiles" in sql.lower()
    ][0]
    assert profile_params[1] == "org-1"  # org_id from the invitation
    assert profile_params[3] == "member"  # role from the invitation
    assert any(
        "update invitations set accepted_at" in sql for sql in sqls
    )
    # A fresh session always starts with a full idle window (DEC-004).
    assert "new-1" in app_module.last_activity


def test_accept_unknown_token_returns_404(client, fake_db):
    fake_db["invitation_rows"] = []

    response = _accept(client, token="no-such-token")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Invitation not found"


def test_accept_used_invitation_returns_410(client, fake_db):
    fake_db["invitation_rows"] = [
        dict(future_invitation, accepted_at=NOW - timedelta(hours=1))
    ]

    response = _accept(client)

    assert response.status_code == 410
    assert response.get_json()["error"] == "This invitation has already been used"


def test_accept_expired_invitation_returns_410(client, fake_db):
    fake_db["invitation_rows"] = [
        dict(future_invitation, expires_at=NOW - timedelta(minutes=1))
    ]

    response = _accept(client)

    assert response.status_code == 410
    assert response.get_json()["error"] == "This invitation has expired"


def test_accept_rejects_short_password(client, fake_db):
    fake_db["invitation_rows"] = [dict(future_invitation)]

    response = _accept(client, payload={"full_name": "Jane", "password": "short"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "Password must be at least 8 characters"


def test_accept_duplicate_email_returns_409(client, fake_db):
    fake_db["invitation_rows"] = [dict(future_invitation)]
    fake_db["unique_violation_on_insert_users"] = True

    response = _accept(client)

    assert response.status_code == 409
    assert response.get_json()["error"] == "An account with that email already exists"


def test_accept_returns_503_when_database_unreachable(client, fake_db):
    fake_db["raise_on_query"] = __import__("psycopg").OperationalError(
        "connection refused"
    )

    response = _accept(client)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
