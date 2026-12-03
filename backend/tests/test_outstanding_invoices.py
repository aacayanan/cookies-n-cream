"""Tests for the outstanding invoices report (C6, ORD-016).

Covers the amount due / due date / days overdue arithmetic (pure function),
customer sort and subtotals, the as-of and customer filters (GEN-018 parts),
org scoping, auth, bad input, and the database-unreachable 503 path.
"""

from datetime import date

import psycopg
import pytest

import app as app_module

URL = "/api/reports/outstanding-invoices"


def invoice_row(**overrides):
    row = {
        "order_id": "ord-1",
        "order_number": 1001,
        "status": "delivered",
        "invoice_date": "2026-11-01T10:00:00+00:00",
        "total_amount": "1200.00",
        "amount_paid": "200.00",
        "customer_id": "cust-1",
        "customer_name": "ACME Distribution",
    }
    row.update(overrides)
    return row


def report_query(fake_db):
    return next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "order_payments" in sql.lower()
    )


# --- The arithmetic (pure) ----------------------------------------------------


def test_line_computes_amount_due_due_date_and_days_overdue():
    line = app_module.build_outstanding_invoice(invoice_row(), date(2026, 12, 11))

    assert line["invoice_date"] == "2026-11-01"
    assert line["due_date"] == "2026-12-01"  # 30-day interim terms (DEC-009)
    assert line["days_overdue"] == 10
    assert line["total_amount"] == 1200.0
    assert line["amount_paid"] == 200.0
    assert line["amount_due"] == 1000.0


@pytest.mark.parametrize(
    "as_of,expected",
    [(date(2026, 11, 15), 0), (date(2026, 12, 1), 0), (date(2026, 12, 2), 1)],
    ids=["before-due", "on-due-date", "day-after"],
)
def test_days_overdue_is_zero_until_after_the_due_date(as_of, expected):
    line = app_module.build_outstanding_invoice(invoice_row(), as_of)

    assert line["days_overdue"] == expected


def test_amounts_are_exact_for_cents():
    line = app_module.build_outstanding_invoice(
        invoice_row(total_amount="0.30", amount_paid="0.10"), date(2026, 11, 2)
    )

    assert line["amount_due"] == 0.2


# --- Endpoint -----------------------------------------------------------------


def test_report_requires_login(client, fake_db):
    response = client.get(URL)

    assert response.status_code == 401


@pytest.mark.parametrize("role", ["member", "admin"])
def test_report_lists_balances_sorted_by_customer(client, auth, fake_db, role):
    headers = auth(role=role, org_id="org-9")
    fake_db["order_rows"] = [
        invoice_row(order_id="o1", customer_id="c-a", customer_name="Alpha",
                    total_amount="100.00", amount_paid="0"),
        invoice_row(order_id="o2", customer_id="c-a", customer_name="Alpha",
                    total_amount="50.00", amount_paid="20.00"),
        invoice_row(order_id="o3", customer_id="c-b", customer_name="Bravo",
                    total_amount="10.00", amount_paid="0"),
    ]

    response = client.get(f"{URL}?as_of=2026-12-11", headers=headers)

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["as_of"] == "2026-12-11"
    assert data["terms_days"] == 30
    assert [i["order_id"] for i in data["invoices"]] == ["o1", "o2", "o3"]
    assert data["customers"] == [
        {"customer_id": "c-a", "customer_name": "Alpha",
         "invoice_count": 2, "amount_due": 130.0},
        {"customer_id": "c-b", "customer_name": "Bravo",
         "invoice_count": 1, "amount_due": 10.0},
    ]
    assert data["total_due"] == 140.0
    assert data["overdue_count"] == 3

    sql, params = report_query(fake_db)
    assert "order by c.name" in sql
    assert params == ("org-9",)


def test_report_filters_to_one_customer(client, auth, fake_db):
    headers = auth(role="member", org_id="org-1")

    client.get(f"{URL}?customer_id=c-a", headers=headers)

    sql, params = report_query(fake_db)
    assert "and o.customer_id = %s" in sql
    assert params == ("org-1", "c-a")


def test_empty_report(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get(URL, headers=headers)

    data = response.get_json()["data"]
    assert data["invoices"] == []
    assert data["customers"] == []
    assert data["total_due"] == 0
    assert data["as_of"] == date.today().isoformat()


def test_bad_as_of_is_rejected(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get(f"{URL}?as_of=12/11/2026", headers=headers)

    assert response.status_code == 400


def test_report_returns_503_when_database_is_down(client, auth, fake_db):
    headers = auth(role="member")
    fake_db["query_raise_on"] = "order_payments"
    fake_db["query_raise"] = psycopg.OperationalError("down")

    response = client.get(URL, headers=headers)

    assert response.status_code == 503
