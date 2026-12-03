"""Tests for the authenticated /api/flavors read used by the inventory cards."""

import pytest
import psycopg

URL = "/api/flavors"

FLAVOR = {
    "id": "flavor-1",
    "name": "Classic Vanilla",
    "description": "Smooth, creamy, and versatile.",
    "image_key": "classic-vanilla.jpg",
    "sort_order": 0,
}


def test_flavors_rejects_missing_authorization_header(client):
    response = client.get(URL)

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


@pytest.mark.parametrize("role", ["member", "admin"])
def test_flavors_returns_active_catalogue(client, auth, fake_db, role):
    headers = auth(role=role)
    fake_db["flavor_rows"] = [FLAVOR]

    response = client.get(URL, headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"] == [FLAVOR]
    # The catalogue is the real table, filtered to active flavors.
    sqls = [sql.lower() for sql, _ in fake_db["query_calls"]]
    assert any("from product_flavors" in sql for sql in sqls)
    assert any("where is_active" in sql for sql in sqls)
    assert any("order by sort_order, name" in sql for sql in sqls)


def test_flavors_returns_500_on_unexpected_error(client, auth, fake_db):
    headers = auth()
    fake_db["query_raise_on"] = "product_flavors"
    fake_db["query_raise"] = RuntimeError("boom")

    response = client.get(URL, headers=headers)

    assert response.status_code == 500
    assert response.get_json()["error"] == "Unable to retrieve flavors"


def test_flavors_returns_503_when_database_unreachable(client, auth, fake_db):
    headers = auth()
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get(URL, headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
