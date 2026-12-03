"""Tests for the field value lists API (C6, GEN-012).

Covers: everyone in the org reads lists; only admins replace or reset them
(server-side); writes are scoped to the caller's organization and replace
the list in one transaction; input cleaning and validation; and the
database-unreachable 503 path.
"""

import psycopg
import pytest

import app as app_module

LIST_URL = "/api/value-lists/customer.state"


def list_queries(fake_db):
    return [
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "value_list_items" in sql.lower()
    ]


def list_executes(fake_db):
    return [
        (sql, params)
        for sql, params in fake_db["transaction_executes"]
        if "value_list_items" in sql.lower()
    ]


# --- Authentication -----------------------------------------------------------


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_value_lists_require_login(client, fake_db, method):
    response = getattr(client, method)(LIST_URL, json={"values": ["WA"]})

    assert response.status_code == 401
    assert list_queries(fake_db) == []
    assert list_executes(fake_db) == []


# --- Reading: any role --------------------------------------------------------


@pytest.mark.parametrize("role", ["member", "admin"])
def test_any_role_can_read_a_list(client, auth, fake_db, role):
    headers = auth(role=role, org_id="org-7")
    fake_db["value_list_rows"] = [{"value": "WA"}, {"value": "OR"}]

    response = client.get(LIST_URL, headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "key": "customer.state",
        "values": ["WA", "OR"],
        "customized": True,
    }
    sql, params = list_queries(fake_db)[0]
    assert "order by sort_order" in sql
    assert params == ("org-7", "customer.state")


def test_uncustomized_list_reports_customized_false(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get(LIST_URL, headers=headers)

    assert response.get_json()["data"] == {
        "key": "customer.state",
        "values": [],
        "customized": False,
    }


# --- Writing: admins only -----------------------------------------------------


@pytest.mark.parametrize("method", ["put", "delete"], ids=["replace", "reset"])
def test_member_cannot_change_a_list(client, auth, fake_db, method):
    headers = auth(role="member")

    response = getattr(client, method)(
        LIST_URL, json={"values": ["XX"]}, headers=headers
    )

    assert response.status_code == 403
    assert list_queries(fake_db) == []
    assert list_executes(fake_db) == []


def test_admin_replaces_list_in_one_transaction(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1", user_id="admin-1")

    response = client.put(
        LIST_URL,
        json={"values": [" WA ", "OR", "", "wa", "CA"], "org_id": "org-2"},
        headers=headers,
    )

    assert response.status_code == 200
    # Trimmed, blanks and case-insensitive duplicates dropped, order kept.
    assert response.get_json()["data"]["values"] == ["WA", "OR", "CA"]

    executes = list_executes(fake_db)
    assert "delete from value_list_items" in executes[0][0]
    assert executes[0][1] == ("org-1", "customer.state")
    inserts = [params for sql, params in executes[1:]]
    # Org and author come from the session, never from the request body.
    assert inserts == [
        ("org-1", "customer.state", "WA", 0, "admin-1"),
        ("org-1", "customer.state", "OR", 1, "admin-1"),
        ("org-1", "customer.state", "CA", 2, "admin-1"),
    ]


def test_admin_can_reset_a_list(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")

    response = client.delete(LIST_URL, headers=headers)

    assert response.status_code == 204
    sql, params = list_queries(fake_db)[0]
    assert "delete from value_list_items" in sql
    assert params == ("org-1", "customer.state")


# --- Validation ---------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"values": "WA"},
        {"values": []},
        {"values": ["", "   "]},
        {"values": ["WA", 3]},
        {"values": ["x" * 101]},
    ],
    ids=["missing", "not-a-list", "empty", "only-blanks", "non-string", "too-long"],
)
def test_replace_rejects_bad_values(client, auth, fake_db, payload):
    headers = auth(role="admin")

    response = client.put(LIST_URL, json=payload, headers=headers)

    assert response.status_code == 400
    assert list_executes(fake_db) == []


def test_replace_rejects_too_many_values(client, auth, fake_db):
    headers = auth(role="admin")
    values = [f"V{i}" for i in range(app_module.VALUE_LIST_MAX_ITEMS + 1)]

    response = client.put(LIST_URL, json={"values": values}, headers=headers)

    assert response.status_code == 400


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_invalid_list_key_is_rejected(client, auth, fake_db, method):
    headers = auth(role="admin")

    response = getattr(client, method)(
        "/api/value-lists/Customer.State", json={"values": ["WA"]}, headers=headers
    )

    assert response.status_code == 400


# --- Database unavailable -----------------------------------------------------


def test_read_returns_503_when_database_is_down(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["query_raise_on"] = "value_list_items"
    fake_db["query_raise"] = psycopg.OperationalError("down")

    response = client.get(LIST_URL, headers=headers)

    assert response.status_code == 503
