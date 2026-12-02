"""Tests for the customers CRUD API (C2, notebook UT-024..UT-029).

Covers validation (name + shipping address required, status enum, email
format), hyphenated-name handling, org-scoped reads, the admin-only write
matrix (DEC-002), the wildcard search wiring, delete restrictions, and the
database-unreachable 503 path.
"""

import psycopg
import pytest

import app as app_module


def customer_row(**overrides):
    row = {
        "id": "cust-1",
        "name": "ACME Distribution",
        "email": "orders@acme.example",
        "phone": "555-0142",
        "status": "preferred",
        "notes": "Weekly orders",
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


def customer_query(fake_db):
    """The first query against the `customers` table (not the profile lookup)."""
    return next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from customers" in sql.lower()
    )


def address_row(kind, line_1, **overrides):
    row = {
        "customer_id": "cust-1",
        "kind": kind,
        "address_line_1": line_1,
        "address_line_2": None,
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98104",
    }
    row.update(overrides)
    return row


VALID_PAYLOAD = {
    "name": "ACME Distribution",
    "email": "orders@acme.example",
    "phone": "555-0142",
    "status": "preferred",
    "notes": "Weekly orders",
    "shipping_address": {
        "address_line_1": "1200 Harbor Blvd",
        "address_line_2": "Suite 400",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98104",
    },
    "billing_address": {
        "address_line_1": "PO Box 99",
        "address_line_2": None,
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98111",
    },
}


# --- Authentication -----------------------------------------------------------


def test_list_customers_rejects_missing_authorization(client, fake_db):
    response = client.get("/api/customers")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"


def test_list_customers_rejects_unknown_token(client, monkeypatch):
    monkeypatch.setattr(app_module.auth_store, "resolve_token", lambda token: None)

    response = client.get(
        "/api/customers", headers={"Authorization": "Bearer nope"}
    )

    assert response.status_code == 401


# --- Role matrix (DEC-002): members read, admins write ------------------------


def test_member_can_list_customers(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["customer_rows"] = [customer_row()]

    response = client.get("/api/customers", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"][0]["name"] == "ACME Distribution"


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("post", "/api/customers", VALID_PAYLOAD),
        ("put", "/api/customers/cust-1", VALID_PAYLOAD),
        ("delete", "/api/customers/cust-1", None),
    ],
    ids=["create", "update", "delete"],
)
def test_member_cannot_mutate_customers(
    client, auth, fake_db, method, path, payload
):
    headers = auth(role="member")

    if payload is None:
        response = getattr(client, method)(path, headers=headers)
    else:
        response = getattr(client, method)(path, json=payload, headers=headers)

    assert response.status_code == 403
    assert (
        response.get_json()["error"]
        == "You do not have permission to perform this action"
    )
    # The request never reached the view: nothing was written.
    assert fake_db["transaction_executes"] == []


# --- Read (UT-029) ------------------------------------------------------------


def test_list_customers_is_org_scoped(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-7")
    fake_db["customer_rows"] = [customer_row()]

    response = client.get("/api/customers", headers=headers)

    assert response.status_code == 200
    list_sql, list_params = customer_query(fake_db)
    assert "where org_id = %s" in list_sql.lower()
    assert list_params == ("org-7",)


def test_get_customer_returns_nested_addresses(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["customer_rows"] = [customer_row()]
    fake_db["customer_address_rows"] = [
        address_row("shipping", "1200 Harbor Blvd"),
        address_row("billing", "PO Box 99"),
    ]

    response = client.get("/api/customers/cust-1", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["shipping_address"]["address_line_1"] == "1200 Harbor Blvd"
    assert data["billing_address"]["address_line_1"] == "PO Box 99"
    # Lookup is scoped to the caller's organization.
    assert customer_query(fake_db)[1] == ("cust-1", "org-1")


def test_get_unknown_customer_returns_404(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["customer_rows"] = []

    response = client.get("/api/customers/cust-404", headers=headers)

    assert response.status_code == 404
    assert response.get_json()["error"] == "Customer not found"


def test_get_non_uuid_id_returns_404(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["query_raise_on"] = "from customers"
    fake_db["query_raise"] = psycopg.errors.InvalidTextRepresentation(
        "invalid input syntax for type uuid"
    )

    response = client.get("/api/customers/999", headers=headers)

    assert response.status_code == 404


# --- Create (UT-024..UT-027) --------------------------------------------------


def test_create_customer_returns_201_with_both_addresses(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1", user_id="admin-1")
    fake_db["new_customer"] = customer_row()

    response = client.post(
        "/api/customers", json=VALID_PAYLOAD, headers=headers
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["data"]["id"] == "cust-1"
    assert body["data"]["shipping_address"]["address_line_1"] == "1200 Harbor Blvd"
    assert body["data"]["billing_address"]["address_line_1"] == "PO Box 99"

    executes = fake_db["transaction_executes"]
    customer_insert = executes[0]
    assert "insert into customers" in customer_insert[0].lower()
    # org and audit user come from the session, never the request body.
    assert customer_insert[1][0] == "org-1"
    assert customer_insert[1][-1] == "admin-1"

    address_inserts = [
        (sql, params)
        for sql, params in executes
        if "insert into customer_addresses" in sql.lower()
    ]
    assert len(address_inserts) == 2
    assert [params[1] for _, params in address_inserts] == ["shipping", "billing"]


def test_create_accepts_hyphenated_name_verbatim(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["new_customer"] = customer_row(name="Mary-Jane Smith-Lee")
    payload = dict(VALID_PAYLOAD, name="Mary-Jane Smith-Lee")

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 201
    customer_insert = fake_db["transaction_executes"][0]
    # Parameter 1 is the name; it is stored unchanged (GEN-013).
    assert customer_insert[1][1] == "Mary-Jane Smith-Lee"


def test_create_defaults_billing_to_shipping(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["new_customer"] = customer_row()
    payload = {
        key: value
        for key, value in VALID_PAYLOAD.items()
        if key != "billing_address"
    }

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["billing_address"] == data["shipping_address"]

    address_inserts = [
        params
        for sql, params in fake_db["transaction_executes"]
        if "insert into customer_addresses" in sql.lower()
    ]
    shipping, billing = address_inserts
    assert billing[2:] == shipping[2:]


def test_create_rejects_missing_name(client, auth, fake_db):
    headers = auth(role="admin")
    payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "name"}

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Name is required"
    assert fake_db["transaction_executes"] == []


def test_create_rejects_missing_shipping_address(client, auth, fake_db):
    headers = auth(role="admin")
    payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "shipping_address"}

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 400
    assert "Shipping address line 1" in response.get_json()["error"]
    assert fake_db["transaction_executes"] == []


def test_create_rejects_invalid_status(client, auth, fake_db):
    headers = auth(role="admin")
    payload = dict(VALID_PAYLOAD, status="vip")

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 400
    error = response.get_json()["error"]
    assert "preferred" in error and "ok" in error and "shaky" in error
    assert fake_db["transaction_executes"] == []


def test_create_rejects_invalid_email(client, auth, fake_db):
    headers = auth(role="admin")
    payload = dict(VALID_PAYLOAD, email="not-an-email")

    response = client.post("/api/customers", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Enter a valid email address"


# --- Search (UT-028) ----------------------------------------------------------


def test_list_search_translates_glob_and_filters(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")
    fake_db["customer_rows"] = [customer_row(name="Smith-Lee")]
    fake_db["customer_address_rows"] = []

    response = client.get("/api/customers?search=Sm*", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["data"][0]["name"] == "Smith-Lee"

    list_sql, list_params = customer_query(fake_db)
    assert "name ilike %s" in list_sql.lower()
    assert list_params == ("org-1", "%Sm%", "%Sm%", "%Sm%")


# --- Update ------------------------------------------------------------------


def test_update_customer_updates_and_upserts_addresses(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")
    fake_db["new_customer"] = customer_row(name="Updated Name", status="shaky")

    response = client.put(
        "/api/customers/cust-1",
        json=dict(VALID_PAYLOAD, name="Updated Name", status="shaky"),
        headers=headers,
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["name"] == "Updated Name"

    executes = fake_db["transaction_executes"]
    update_sql, update_params = executes[0]
    assert "update customers" in update_sql.lower()
    assert update_params[-1] == "org-1"  # org scope
    assert update_params[-2] == "cust-1"  # target id

    upserts = [
        sql for sql, _ in executes if "on conflict (customer_id, kind)" in sql.lower()
    ]
    assert len(upserts) == 2


def test_update_unknown_customer_returns_404(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["new_customer"] = None  # update ... returning matched nothing

    response = client.put(
        "/api/customers/cust-404", json=VALID_PAYLOAD, headers=headers
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Customer not found"


# --- Delete ------------------------------------------------------------------


def test_delete_customer_returns_204_and_is_org_scoped(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")

    response = client.delete("/api/customers/cust-1", headers=headers)

    assert response.status_code == 204
    delete_sql, delete_params = fake_db["transaction_executes"][0]
    assert "delete from customers" in delete_sql.lower()
    assert delete_params == ("cust-1", "org-1")


def test_delete_unknown_customer_returns_404(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["deleted_customer"] = None

    response = client.delete("/api/customers/cust-404", headers=headers)

    assert response.status_code == 404


def test_delete_customer_with_orders_returns_409(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["execute_raise_on"] = "delete from customers"
    fake_db["execute_raise"] = psycopg.errors.ForeignKeyViolation(
        "violates foreign key constraint"
    )

    response = client.delete("/api/customers/cust-1", headers=headers)

    assert response.status_code == 409
    assert (
        response.get_json()["error"]
        == "Customer has orders and cannot be deleted"
    )


# --- Database unavailable -----------------------------------------------------


def test_list_customers_returns_503_when_database_unreachable(
    client, auth, fake_db
):
    headers = auth(role="admin")
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get("/api/customers", headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
