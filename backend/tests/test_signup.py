"""Tests for the /api/signup endpoint and its input validation."""

import pytest
import psycopg

import app as app_module

valid_payload = {
    "full_name": "Jane Doe",
    "email": "jane@example.com",
    "password": "super-secret-1",
}


# --- Validation -------------------------------------------------------------


@pytest.mark.parametrize(
    "payload, expected_error",
    [
        ({"email": "user@example.com", "password": "super-secret-1"}, "Full name is required"),
        ({"full_name": "  ", "email": "user@example.com", "password": "super-secret-1"}, "Full name is required"),
        ({"full_name": "Jane", "password": "super-secret-1"}, "Email and password are required"),
        ({"full_name": "Jane", "email": "", "password": "super-secret-1"}, "Email and password are required"),
        ({"full_name": "Jane", "email": "user@example.com", "password": "short"}, "Password must be at least 8 characters"),
        ({"full_name": "Jane", "email": "user@example.com"}, "Password must be at least 8 characters"),
    ],
    ids=[
        "missing_name",
        "blank_name",
        "missing_email",
        "empty_email",
        "short_password",
        "missing_password",
    ],
)
def test_signup_rejects_invalid_payload(client, payload, expected_error):
    response = client.post("/api/signup", json=payload)

    assert response.status_code == 400
    assert response.get_json()["error"] == expected_error


def test_signup_rejects_non_object_json(client):
    response = client.post("/api/signup", json=["not", "an", "object"])

    assert response.status_code == 400
    assert "error" in response.get_json()


# --- Endpoint behavior ------------------------------------------------------


def test_signup_returns_503_when_database_unreachable(client, fake_db):
    fake_db["transaction_raise"] = psycopg.OperationalError("connection refused")

    response = client.post("/api/signup", json=valid_payload)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"


def test_signup_creates_user_profile_and_session_in_one_transaction(
    client, fake_db, fixed_session
):
    response = client.post("/api/signup", json=valid_payload)

    body = response.get_json()
    assert response.status_code == 201
    assert body["message"] == "Account created"
    assert body["user"] == {"id": "new-1", "email": "jane@example.com"}
    assert body["session"] == dict(fixed_session)

    # User and profile inserts happen in the same transaction; the stored
    # password is a bcrypt hash, never the plaintext.
    sqls = [sql for sql, _ in fake_db["transaction_executes"]]
    assert any("insert into users" in s.lower() for s in sqls)
    assert any("insert into profiles" in s.lower() for s in sqls)
    users_params = [
        params
        for sql, params in fake_db["transaction_executes"]
        if "insert into users" in sql.lower()
    ][0]
    assert users_params[0] == "jane@example.com"
    assert users_params[1].startswith("$2b$")


def test_signup_duplicate_email_returns_409(client, fake_db):
    fake_db["unique_violation_on_insert_users"] = True

    response = client.post("/api/signup", json=valid_payload)

    assert response.status_code == 409
    assert response.get_json()["error"] == "An account with that email already exists"


def test_signup_returns_502_on_unexpected_error(client, fake_db):
    fake_db["transaction_raise"] = RuntimeError("connection reset")

    response = client.post("/api/signup", json=valid_payload)

    assert response.status_code == 502
    assert response.get_json()["error"] == "Account creation is unavailable"
