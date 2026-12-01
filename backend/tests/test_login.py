"""Tests for the /api/login endpoint and its email/password input validation."""

import pytest
import psycopg

import app as app_module
import auth_store


def make_user(
    email="user@example.com", password="hunter2", id="abc-123", is_active=True
):
    return {
        "id": id,
        "email": email,
        "password_hash": auth_store.hash_password(password),
        "role": "member",
        "org_id": "org-1",
        "org_name": "Dev Org",
        "is_active": is_active,
    }


# --- Validation of email/password input ---------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {},  # no fields at all
        {"email": "user@example.com"},  # missing password
        {"password": "hunter2"},  # missing email
        {"email": "", "password": "hunter2"},  # empty email
        {"email": "user@example.com", "password": ""},  # empty password
        {"email": "   ", "password": "hunter2"},  # whitespace-only email
        {"email": None, "password": "hunter2"},  # null email
        {"email": "user@example.com", "password": None},  # null password
    ],
    ids=[
        "empty_body",
        "missing_password",
        "missing_email",
        "empty_email",
        "empty_password",
        "whitespace_email",
        "null_email",
        "null_password",
    ],
)
def test_login_rejects_missing_or_blank_credentials(client, payload):
    response = client.post("/api/login", json=payload)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Email and password are required"


def test_login_rejects_non_json_body(client):
    response = client.post("/api/login", data="email=user@example.com")

    assert response.status_code == 400
    assert "error" in response.get_json()


@pytest.mark.parametrize(
    "payload",
    [["user@example.com"], "user@example.com"],
    ids=["array_body", "string_body"],
)
def test_login_rejects_non_object_json(client, payload):
    response = client.post("/api/login", json=payload)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Email and password are required"


def test_login_strips_whitespace_from_email(client, fake_db, fixed_session):
    fake_db["user_rows"] = [make_user()]

    response = client.post(
        "/api/login",
        json={"email": "  user@example.com  ", "password": "hunter2"},
    )

    assert response.status_code == 200
    assert fake_db["query_calls"][0][1] == ("user@example.com",)


# --- /api/login endpoint behavior --------------------------------------------


def test_health_endpoint_reports_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_login_success_returns_user(client, fake_db, fixed_session):
    fake_db["user_rows"] = [make_user()]

    response = client.post(
        "/api/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )

    body = response.get_json()
    assert response.status_code == 200
    assert body["message"] == "Login successful"
    assert body["user"] == {
        "id": "abc-123",
        "email": "user@example.com",
        "role": "member",
        "org": {"id": "org-1", "name": "Dev Org"},
    }
    # The local session payload: opaque token + unix-seconds expiry.
    assert body["session"] == dict(fixed_session)


def test_login_with_deactivated_account_returns_401(client, fake_db):
    fake_db["user_rows"] = [make_user(is_active=False)]

    response = client.post(
        "/api/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Account is deactivated"


def test_login_with_wrong_password_returns_401(client, fake_db):
    fake_db["user_rows"] = [make_user()]

    response = client.post(
        "/api/login",
        json={"email": "user@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid email or password"


def test_login_with_unknown_email_returns_401(client, fake_db):
    fake_db["user_rows"] = []

    response = client.post(
        "/api/login",
        json={"email": "nobody@example.com", "password": "hunter2"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid email or password"


def test_login_returns_503_when_database_unreachable(client, fake_db):
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.post(
        "/api/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"


def test_login_returns_502_on_unexpected_error(client, fake_db):
    fake_db["raise_on_query"] = RuntimeError("connection reset")

    response = client.post(
        "/api/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )

    assert response.status_code == 502
    assert response.get_json()["error"] == "Unable to process authentication"
