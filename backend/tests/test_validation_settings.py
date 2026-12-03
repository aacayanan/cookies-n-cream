"""Tests for user-maintained validation settings (C6, GEN-011).

Covers: everyone reads the settings with defaults filled in; only admins
change or reset them (server-side); range and format checks; org scoping;
and that the settings actually drive the order limits (ORD-012) and the
invoice payment terms of the outstanding-invoices report (ORD-016).
"""

from decimal import Decimal

import psycopg
import pytest

import app as app_module
import order_logic

URL = "/api/settings/validation"


def setting_queries(fake_db):
    return [
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "validation_settings" in sql.lower()
    ]


# --- Reading ------------------------------------------------------------------


def test_settings_require_login(client, fake_db):
    assert client.get(URL).status_code == 401


@pytest.mark.parametrize("role", ["member", "admin"])
def test_any_role_reads_defaults(client, auth, fake_db, role):
    headers = auth(role=role, org_id="org-5")

    response = client.get(URL, headers=headers)

    assert response.status_code == 200
    data = {row["key"]: row for row in response.get_json()["data"]}
    assert data["order_limit.ok"]["value"] == 3000.0
    assert data["order_limit.shaky"]["value"] == 500.0
    assert data["invoice.terms_days"]["value"] == 30
    assert not any(row["customized"] for row in data.values())
    _, params = setting_queries(fake_db)[0]
    assert params == ("org-5",)


def test_saved_values_override_defaults(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["validation_setting_rows"] = [
        {"setting_key": "order_limit.ok", "value": Decimal("4500.00")},
        {"setting_key": "retired.setting", "value": Decimal("1")},
    ]

    data = {
        row["key"]: row
        for row in client.get(URL, headers=headers).get_json()["data"]
    }

    assert data["order_limit.ok"]["value"] == 4500.0
    assert data["order_limit.ok"]["customized"] is True
    assert data["order_limit.shaky"]["customized"] is False
    assert "retired.setting" not in data


# --- Writing: admins only -----------------------------------------------------


@pytest.mark.parametrize("method", ["put", "delete"], ids=["update", "reset"])
def test_member_cannot_change_settings(client, auth, fake_db, method):
    headers = auth(role="member")

    response = getattr(client, method)(
        f"{URL}/order_limit.ok", json={"value": 99999}, headers=headers
    )

    assert response.status_code == 403
    assert setting_queries(fake_db) == []


def test_admin_updates_a_setting(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1", user_id="admin-1")

    response = client.put(
        f"{URL}/order_limit.shaky",
        json={"value": "750.50", "org_id": "org-2"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["value"] == 750.5
    sql, params = setting_queries(fake_db)[0]
    assert "on conflict (org_id, setting_key)" in sql
    assert params == ("org-1", "order_limit.shaky", Decimal("750.50"), "admin-1")


def test_admin_resets_a_setting(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-1")

    response = client.delete(f"{URL}/invoice.terms_days", headers=headers)

    assert response.status_code == 204
    sql, params = setting_queries(fake_db)[0]
    assert "delete from validation_settings" in sql
    assert params == ("org-1", "invoice.terms_days")


@pytest.mark.parametrize("method", ["put", "delete"])
def test_unknown_setting_is_404(client, auth, fake_db, method):
    headers = auth(role="admin")

    response = getattr(client, method)(
        f"{URL}/made.up", json={"value": 1}, headers=headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "key,value",
    [
        ("order_limit.ok", -1),
        ("order_limit.ok", 1000001),
        ("order_limit.ok", "abc"),
        ("order_limit.ok", None),
        ("order_limit.ok", True),
        ("order_limit.ok", "NaN"),
        ("order_limit.ok", "10.001"),
        ("invoice.terms_days", 7.5),
        ("invoice.terms_days", 366),
    ],
    ids=["negative", "too-big", "text", "missing", "bool", "nan",
         "three-decimals", "fractional-days", "too-many-days"],
)
def test_bad_values_are_rejected(client, auth, fake_db, key, value):
    headers = auth(role="admin")

    response = client.put(f"{URL}/{key}", json={"value": value}, headers=headers)

    assert response.status_code == 400
    assert setting_queries(fake_db) == []


def test_read_returns_503_when_database_is_down(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["query_raise_on"] = "validation_settings"
    fake_db["query_raise"] = psycopg.OperationalError("down")

    assert client.get(URL, headers=headers).status_code == 503


# --- The settings drive the business rules ------------------------------------


def test_order_limit_uses_given_limits():
    limits = {"ok": Decimal("100"), "shaky": Decimal("10"), "preferred": None}

    assert order_logic.check_order_limit("ok", "150.00", limits) == (
        False,
        Decimal("100"),
    )
    assert order_logic.check_order_limit("shaky", "10.00", limits) == (
        True,
        Decimal("10"),
    )
    assert order_logic.check_order_limit("preferred", "1e9", limits) == (True, None)
    # Without limits it keeps the built-in ORD-012 defaults.
    assert order_logic.check_order_limit("ok", "3000.01") == (
        False,
        Decimal("3000.00"),
    )


def test_org_order_limits_reads_the_org_settings(fake_db):
    fake_db["validation_setting_rows"] = [
        {"setting_key": "order_limit.shaky", "value": Decimal("250")}
    ]

    limits = app_module.org_order_limits("org-1")

    assert limits == {
        "ok": Decimal("3000.00"),
        "shaky": Decimal("250"),
        "preferred": None,
    }


def test_invoice_report_uses_the_org_payment_terms(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["validation_setting_rows"] = [
        {"setting_key": "invoice.terms_days", "value": Decimal("10")}
    ]
    fake_db["order_rows"] = [
        {
            "order_id": "o1",
            "order_number": 1,
            "status": "delivered",
            "invoice_date": "2026-11-01",
            "total_amount": "100.00",
            "amount_paid": "0",
            "customer_id": "c1",
            "customer_name": "Alpha",
        }
    ]

    data = client.get(
        "/api/reports/outstanding-invoices?as_of=2026-11-20", headers=headers
    ).get_json()["data"]

    assert data["terms_days"] == 10
    assert data["invoices"][0]["due_date"] == "2026-11-11"
    assert data["invoices"][0]["days_overdue"] == 9
