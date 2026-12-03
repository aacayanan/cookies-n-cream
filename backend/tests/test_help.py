"""Tests for the contextual help API (C6, GEN-019/020).

Covers: everyone in the org reads help overrides; only admins write or reset
them (server-side, GEN-020); writes are scoped to the caller's organization;
input validation; and the database-unreachable 503 path.
"""

import psycopg
import pytest

import app as app_module


def help_row(key="customer.name", body="Custom help", **overrides):
    row = {
        "help_key": key,
        "body": body,
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


def help_calls(fake_db):
    return [
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "help_content" in sql.lower()
    ]


# --- Authentication -----------------------------------------------------------


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/help"),
        ("put", "/api/help/customer.name"),
        ("delete", "/api/help/customer.name"),
    ],
)
def test_help_requires_login(client, fake_db, method, path):
    response = getattr(client, method)(path, json={"body": "x"})

    assert response.status_code == 401
    assert help_calls(fake_db) == []


# --- Reading: any role --------------------------------------------------------


@pytest.mark.parametrize("role", ["member", "admin"])
def test_any_role_can_read_help(client, auth, fake_db, role):
    headers = auth(role=role)
    fake_db["help_rows"] = [help_row()]

    response = client.get("/api/help", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "customer.name": {
            "body": "Custom help",
            "updated_at": "2026-12-02T00:00:00+00:00",
        }
    }


def test_read_is_scoped_to_callers_org(client, auth, fake_db):
    headers = auth(role="member", org_id="org-42")

    client.get("/api/help", headers=headers)

    sql, params = help_calls(fake_db)[0]
    assert "where org_id = %s" in sql
    assert params == ("org-42",)


def test_read_returns_empty_map_without_overrides(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get("/api/help", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"] == {}


# --- Writing: admins only (GEN-020) -------------------------------------------


@pytest.mark.parametrize(
    "method", ["put", "delete"], ids=["update", "reset"]
)
def test_member_cannot_change_help(client, auth, fake_db, method):
    headers = auth(role="member")

    response = getattr(client, method)(
        "/api/help/customer.name", json={"body": "Hacked"}, headers=headers
    )

    assert response.status_code == 403
    assert help_calls(fake_db) == []


def test_admin_can_update_help(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1", user_id="admin-1")
    fake_db["help_rows"] = [help_row(body="Legal trading name.")]

    response = client.put(
        "/api/help/customer.name",
        json={"body": "  Legal trading name.  "},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["body"] == "Legal trading name."
    sql, params = help_calls(fake_db)[0]
    assert "insert into help_content" in sql
    assert "on conflict (org_id, help_key)" in sql
    # Org and author come from the session, never from the request body.
    assert params == ("org-1", "customer.name", "Legal trading name.", "admin-1")


def test_admin_cannot_write_into_another_org(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")
    fake_db["help_rows"] = [help_row()]

    client.put(
        "/api/help/customer.name",
        json={"body": "Text", "org_id": "org-2"},
        headers=headers,
    )

    _, params = help_calls(fake_db)[0]
    assert params[0] == "org-1"


def test_admin_can_reset_help(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")

    response = client.delete("/api/help/customer.name", headers=headers)

    assert response.status_code == 204
    sql, params = help_calls(fake_db)[0]
    assert "delete from help_content" in sql
    assert params == ("org-1", "customer.name")


# --- Validation ---------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [{}, {"body": ""}, {"body": "   "}, {"body": 42}],
    ids=["missing", "empty", "blank", "not-a-string"],
)
def test_update_requires_body(client, auth, fake_db, payload):
    headers = auth(role="admin")

    response = client.put("/api/help/customer.name", json=payload, headers=headers)

    assert response.status_code == 400
    assert help_calls(fake_db) == []


def test_update_rejects_overlong_body(client, auth, fake_db):
    headers = auth(role="admin")
    body = "x" * (app_module.HELP_BODY_MAX_LENGTH + 1)

    response = client.put(
        "/api/help/customer.name", json={"body": body}, headers=headers
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "key",
    ["Customer.Name", "customer..name", "customer name", ".customer", "a" * 101],
)
@pytest.mark.parametrize("method", ["put", "delete"])
def test_invalid_help_key_is_rejected(client, auth, fake_db, key, method):
    headers = auth(role="admin")

    response = getattr(client, method)(
        f"/api/help/{key}", json={"body": "x"}, headers=headers
    )

    assert response.status_code in (400, 404)
    assert help_calls(fake_db) == []


# --- Database unavailable -----------------------------------------------------


def test_read_returns_503_when_database_is_down(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["query_raise_on"] = "help_content"
    fake_db["query_raise"] = psycopg.OperationalError("down")

    response = client.get("/api/help", headers=headers)

    assert response.status_code == 503
