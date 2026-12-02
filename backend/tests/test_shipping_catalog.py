"""Tests for the shipping catalogue and the regional shipping options (C4).

Covers the maintained lists behind SHP-004/005/006: regions (global),
methods, vendors and rates (org-scoped). Every role may read; only an admin
may write. The options endpoint offers only the methods and vendors that are
authorized for the destination region.
"""

import psycopg
import pytest


def region_row(**overrides):
    row = {
        "id": "region-1",
        "name": "Pacific Northwest",
        "description": "WA / OR",
        "sort_order": 0,
        "is_active": True,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
        "region_name": "Pacific Northwest",
    }
    row.update(overrides)
    return row


def method_row(**overrides):
    row = {
        "id": "method-1",
        "name": "Frozen LTL",
        "shipping_type": "frozen",
        "region_id": "region-1",
        "region_name": "Pacific Northwest",
        "description": "Palletized frozen freight",
        "is_active": True,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


def vendor_row(**overrides):
    row = {
        "id": "vendor-1",
        "name": "Polar Parcel",
        "shipping_type": "frozen",
        "region_id": "region-1",
        "region_name": "Pacific Northwest",
        "rating": "preferred",
        "is_active": True,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


def rate_row(**overrides):
    row = {
        "id": "rate-1",
        "shipping_vendor_id": "vendor-1",
        "shipping_method_id": "method-1",
        "region_id": "region-1",
        "region_name": "Pacific Northwest",
        "rate": 42.50,
        "effective_from": "2026-12-01",
        "is_active": True,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    row.update(overrides)
    return row


COLLECTIONS = ["regions", "methods", "vendors", "rates"]


# --- Reading the catalogue ----------------------------------------------------


@pytest.mark.parametrize("collection", COLLECTIONS)
def test_any_role_may_read_the_catalogue(client, auth, fake_db, collection):
    headers = auth(role="member")

    response = client.get(f"/api/shipping/{collection}", headers=headers)

    assert response.status_code == 200
    assert "data" in response.get_json()


def test_an_unknown_catalogue_is_not_found(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get("/api/shipping/widgets", headers=headers)

    assert response.status_code == 404


def test_the_catalogue_requires_authentication(client, fake_db):
    response = client.get("/api/shipping/methods")

    assert response.status_code == 401


def test_the_org_scoped_collections_are_scoped_to_the_caller(client, auth, fake_db):
    headers = auth(role="member", org_id="org-9")

    client.get("/api/shipping/methods", headers=headers)

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipping_methods" in sql.lower()
    )
    assert "m.org_id = %s" in sql
    assert params == ("org-9",)


def test_the_region_list_is_global(client, auth, fake_db):
    """regions is geography, not one organization's arrangement."""
    headers = auth(role="member", org_id="org-9")

    client.get("/api/shipping/regions", headers=headers)

    sql, _ = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from regions" in sql.lower()
    )
    assert "org_id" not in sql


def test_a_region_is_serialized_with_its_name(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["region_rows"] = [region_row()]

    response = client.get("/api/shipping/regions", headers=headers)

    data = response.get_json()["data"]
    assert data[0]["name"] == "Pacific Northwest"
    assert data[0]["region_name"] == "Pacific Northwest"


def test_a_vendor_is_serialized_with_its_rating(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["vendor_rows"] = [vendor_row()]

    response = client.get("/api/shipping/vendors", headers=headers)

    data = response.get_json()["data"]
    assert data[0]["rating"] == "preferred"
    assert data[0]["shipping_type"] == "frozen"


def test_a_rate_is_serialized_with_its_price(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["rate_rows"] = [rate_row()]

    response = client.get("/api/shipping/rates", headers=headers)

    data = response.get_json()["data"]
    assert data[0]["rate"] == 42.50
    assert data[0]["effective_from"] == "2026-12-01"


# --- Writing the catalogue ----------------------------------------------------


@pytest.mark.parametrize("collection", COLLECTIONS)
def test_a_member_cannot_write_the_catalogue(client, auth, fake_db, collection):
    headers = auth(role="member")

    response = client.post(
        f"/api/shipping/{collection}", json={"name": "New"}, headers=headers
    )

    assert response.status_code == 403
    assert fake_db["transaction_executes"] == []


@pytest.mark.parametrize("collection", COLLECTIONS)
def test_an_admin_may_write_the_catalogue(client, auth, fake_db, collection):
    headers = auth(role="admin")

    payload = {"name": "New"}
    row = {
        "id": "new-1",
        "name": "New",
        "is_active": True,
        "created_at": "2026-12-02T00:00:00+00:00",
        "updated_at": "2026-12-02T00:00:00+00:00",
    }
    if collection == "regions":
        row.update({"description": None, "sort_order": 0})
    if collection in ("methods", "vendors"):
        payload.update({"shipping_type": "frozen", "region_id": "region-1"})
        row.update({"shipping_type": "frozen", "region_id": "region-1"})
    if collection == "vendors":
        row["rating"] = "ok"
    if collection == "methods":
        row["description"] = None
    if collection == "rates":
        payload.update(
            {
                "shipping_vendor_id": "vendor-1",
                "shipping_method_id": "method-1",
                "region_id": "region-1",
                "rate": 10,
            }
        )
        row.update(
            {
                "shipping_vendor_id": "vendor-1",
                "shipping_method_id": "method-1",
                "region_id": "region-1",
                "rate": 10.0,
                "effective_from": "2026-12-02",
            }
        )
    fake_db["fetchone_queue"] = [row]

    response = client.post(
        f"/api/shipping/{collection}", json=payload, headers=headers
    )

    assert response.status_code == 201


@pytest.mark.parametrize(
    "collection,payload,expected",
    [
        ("regions", {}, "Name is required"),
        (
            "methods",
            {"name": "Frozen", "region_id": "region-1"},
            "Shipping type is required",
        ),
        (
            "methods",
            {"name": "Frozen", "shipping_type": "frozen"},
            "Region is required",
        ),
        (
            "vendors",
            {
                "name": "Polar",
                "shipping_type": "frozen",
                "region_id": "region-1",
                "rating": "excellent",
            },
            "Rating must be 'preferred', 'ok' or 'poor'",
        ),
        (
            "rates",
            {"name": "Rate", "shipping_vendor_id": "vendor-1"},
            "Shipping method is required",
        ),
        (
            "rates",
            {
                "name": "Rate",
                "shipping_vendor_id": "vendor-1",
                "shipping_method_id": "method-1",
                "region_id": "region-1",
                "rate": -1,
            },
            "Rate must be a number of zero or more",
        ),
    ],
    ids=[
        "no-name",
        "method-no-type",
        "method-no-region",
        "vendor-bad-rating",
        "rate-no-method",
        "rate-negative",
    ],
)
def test_catalogue_writes_reject_an_incomplete_payload(
    client, auth, fake_db, collection, payload, expected
):
    headers = auth(role="admin")

    response = client.post(
        f"/api/shipping/{collection}", json=payload, headers=headers
    )

    assert response.status_code == 400
    assert expected in response.get_json()["error"]
    assert fake_db["transaction_executes"] == []


def test_a_duplicate_catalogue_name_is_a_conflict(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["execute_raise_on"] = "insert into shipping_methods"
    fake_db["execute_raise"] = psycopg.errors.UniqueViolation("duplicate key")

    response = client.post(
        "/api/shipping/methods",
        json={
            "name": "Frozen LTL",
            "shipping_type": "frozen",
            "region_id": "region-1",
        },
        headers=headers,
    )

    assert response.status_code == 409


def test_a_catalogue_entry_in_use_cannot_be_deleted(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["query_raise_on"] = "delete from shipping_methods"
    fake_db["query_raise"] = psycopg.errors.ForeignKeyViolation(
        "still referenced"
    )

    response = client.delete(
        "/api/shipping/methods/method-1", headers=headers
    )

    assert response.status_code == 409
    assert "in use" in response.get_json()["error"]


def test_deleting_an_unknown_catalogue_entry_is_not_found(client, auth, fake_db):
    headers = auth(role="admin")

    response = client.delete("/api/shipping/methods/nope", headers=headers)

    assert response.status_code == 404


# --- The regional shipping options (SHP-004/005/006) -------------------------


def test_shipping_options_offer_the_maintained_rates(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["rate_rows"] = [
        {
            "rate_id": "rate-1",
            "rate": 42.50,
            "method_id": "method-1",
            "method_name": "Frozen LTL",
            "shipping_type": "frozen",
            "vendor_id": "vendor-1",
            "vendor_name": "Polar Parcel",
            "rating": "preferred",
            "region_id": "region-1",
            "region_name": "Pacific Northwest",
        }
    ]

    response = client.get("/api/shipping/options?region_id=region-1", headers=headers)

    assert response.status_code == 200
    options = response.get_json()["data"]
    assert options[0]["shipping_method_name"] == "Frozen LTL"
    assert options[0]["shipping_vendor_name"] == "Polar Parcel"
    assert options[0]["vendor_rating"] == "preferred"
    assert options[0]["rate"] == 42.50


def test_shipping_options_filter_by_region(client, auth, fake_db):
    headers = auth(role="member")

    client.get("/api/shipping/options?region_id=region-1", headers=headers)

    sql, params = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipping_rates" in sql.lower()
    )
    assert "r.region_id = %s::uuid" in sql
    assert "region-1" in params


def test_shipping_options_exclude_a_type_mismatched_vendor(client, auth, fake_db):
    """SHP-005: a vendor is authorized only for methods of its own type."""
    headers = auth(role="member")

    client.get("/api/shipping/options", headers=headers)

    sql, _ = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipping_rates" in sql.lower()
    )
    assert "m.shipping_type = v.shipping_type" in sql


def test_shipping_options_exclude_a_future_rate(client, auth, fake_db):
    headers = auth(role="member")

    client.get("/api/shipping/options", headers=headers)

    sql, _ = next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "from shipping_rates" in sql.lower()
    )
    assert "r.effective_from <= current_date" in sql


def test_shipping_options_read_the_region_from_a_customers_address(
    client, auth, fake_db
):
    headers = auth(role="member")
    fake_db["customer_address_rows"] = [
        {
            "customer_id": "cust-1",
            "kind": "shipping",
            "address_line_1": "1200 Harbor Blvd",
            "address_line_2": None,
            "city": "Seattle",
            "state": "WA",
            "postal_code": "98104",
            "region_id": "region-1",
        }
    ]

    response = client.get(
        "/api/shipping/options?customer_id=cust-1", headers=headers
    )

    assert response.status_code == 200
    assert response.get_json()["region_id"] == "region-1"


def test_shipping_options_report_an_unavailable_database(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["raise_on_query"] = psycopg.OperationalError("connection refused")

    response = client.get("/api/shipping/options", headers=headers)

    assert response.status_code == 503
    assert response.get_json()["error"] == "Database is unavailable"
