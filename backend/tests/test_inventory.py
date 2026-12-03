"""Tests for authentication on data endpoints and the /api/inventory read."""

import pytest
import psycopg

import app as app_module

fake_user = {"user_id": "u-1", "email": "user@example.com", "revoked": False}


@pytest.fixture()
def valid_token(monkeypatch, fake_db):
    """Session lookup succeeds for any token, with a usable profile row."""
    monkeypatch.setattr(
        app_module.auth_store, "resolve_token", lambda token: dict(fake_user)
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
    return "Bearer good-token"


@pytest.fixture()
def unresolvable_token(monkeypatch):
    """Session lookup finds nothing (unknown/expired/revoked-row token)."""
    monkeypatch.setattr(app_module.auth_store, "resolve_token", lambda token: None)


# --- /api/inventory requires authentication -----------------------------------


def test_inventory_rejects_missing_authorization_header(client, valid_token):
    response = client.get("/api/inventory")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


@pytest.mark.parametrize(
    "header",
    [
        "",  # empty header
        "token-without-scheme",  # no Bearer prefix
        "Basic abc123",  # wrong scheme
        "Bearer ",  # empty token
        "Bearer    ",  # whitespace-only token
    ],
    ids=["empty", "no_scheme", "wrong_scheme", "empty_token", "whitespace_token"],
)
def test_inventory_rejects_malformed_authorization_header(
    client, valid_token, header
):
    response = client.get("/api/inventory", headers={"Authorization": header})

    assert response.status_code == 401


def test_inventory_rejects_unknown_token(client, unresolvable_token):
    response = client.get(
        "/api/inventory", headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid or expired token"


def test_inventory_rejects_revoked_token(client, monkeypatch):
    monkeypatch.setattr(
        app_module.auth_store,
        "resolve_token",
        lambda token: dict(fake_user, revoked=True),
    )

    response = client.get(
        "/api/inventory", headers={"Authorization": "Bearer revoked-token"}
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid or expired token"


def test_inventory_returns_items_for_valid_token(client, fake_db, valid_token):
    fake_db["inventory_rows"] = [
        {
            "id": "i-1",
            "flavor_id": "flavor-1",
            "sku": "SKU-001",
            "name": "Widget",
            "unit_price": 12.5,
        }
    ]

    response = client.get("/api/inventory", headers={"Authorization": "Bearer good-token"})

    assert response.status_code == 200
    assert response.get_json()["data"] == [
        {
            "id": "i-1",
            "flavor_id": "flavor-1",
            "sku": "SKU-001",
            "name": "Widget",
            "unit_price": 12.5,
        }
    ]
    # Reads must come from the real schema table and select the flavor link
    # the inventory cards group by (fake_db returns rows verbatim, so the
    # payload assertion alone would not catch a missing column).
    sqls = [sql.lower() for sql, _ in fake_db["query_calls"]]
    assert any("from inventory_items" in sql for sql in sqls)
    assert any("i.flavor_id" in sql for sql in sqls)
    # Retired catalogue rows have order/movement history; the read hides them
    # instead of deleting them (INV-006).
    assert any("where i.is_active" in sql for sql in sqls)


def test_inventory_returns_503_when_database_unreachable(
    client, fake_db, valid_token
):
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get(
        "/api/inventory", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"


# --- Public endpoints stay public ---------------------------------------------


def test_health_stays_public(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_login_stays_public_and_signup_is_retired(client):
    # Login validates input before touching the DB, so bad input proves it
    # was reached without any Authorization header. Signup is retired
    # (DEC-003): any request gets a clean 410, not a 404.
    login = client.post("/api/login", json={})
    signup = client.post("/api/signup", json={})

    assert login.status_code == 400
    assert signup.status_code == 410
    assert "invitation" in signup.get_json()["error"].lower()


# --- CORS allowlist -----------------------------------------------------------


def test_cors_allows_configured_origin(client):
    response = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.headers.get("Access-Control-Allow-Origin") == (
        "http://localhost:5173"
    )


def test_cors_rejects_unlisted_origin(client):
    response = client.get(
        "/api/health",
        headers={"Origin": "http://evil.example.com"},
    )

    assert response.headers.get("Access-Control-Allow-Origin") is None
