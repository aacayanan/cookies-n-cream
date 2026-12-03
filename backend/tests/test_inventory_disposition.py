"""Tests for the inventory disposition summary (C6, INV-010).

Covers the period pivot and period end dates (pure), week/month/year
grouping passed to SQL, the date range and item filters, the C1 scoping
rule (members see only their org's order movements, admins see all), auth,
bad input, and the database-unreachable 503 path.
"""

from datetime import date

import psycopg
import pytest

import app as app_module

URL = "/api/reports/inventory-disposition"


def movement_query(fake_db):
    return next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if "inventory_movements" in sql.lower()
    )


# --- The pivot (pure) ---------------------------------------------------------


def test_summary_pivots_dispositions_into_one_row_per_period():
    rows = [
        {"period_start": "2026-11-01", "disposition": "shipped", "quantity": 40},
        {"period_start": "2026-11-01", "disposition": "spoilage", "quantity": 3},
        {"period_start": "2026-10-01", "disposition": "defective", "quantity": 2},
        {"period_start": "2026-10-01", "disposition": "shipped", "quantity": 10},
    ]

    summary, totals = app_module.build_disposition_summary(rows, "month")

    assert summary == [
        {"period_start": "2026-10-01", "period_end": "2026-10-31",
         "shipped": 10, "defective": 2, "spoilage": 0, "total": 12},
        {"period_start": "2026-11-01", "period_end": "2026-11-30",
         "shipped": 40, "defective": 0, "spoilage": 3, "total": 43},
    ]
    assert totals == {"shipped": 50, "defective": 2, "spoilage": 3, "total": 55}


@pytest.mark.parametrize(
    "start,period,end",
    [
        (date(2026, 11, 30), "week", date(2026, 12, 6)),
        (date(2026, 2, 1), "month", date(2026, 2, 28)),
        (date(2028, 2, 1), "month", date(2028, 2, 29)),
        (date(2026, 12, 1), "month", date(2026, 12, 31)),
        (date(2026, 1, 1), "year", date(2026, 12, 31)),
    ],
    ids=["week", "february", "leap-february", "december", "year"],
)
def test_period_end(start, period, end):
    assert app_module._period_end(start, period) == end


def test_empty_summary():
    assert app_module.build_disposition_summary([], "week") == (
        [],
        {"shipped": 0, "defective": 0, "spoilage": 0, "total": 0},
    )


# --- Endpoint -----------------------------------------------------------------


def test_report_requires_login(client, fake_db):
    assert client.get(URL).status_code == 401


@pytest.mark.parametrize("period", ["week", "month", "year"])
def test_period_is_passed_to_date_trunc(client, auth, fake_db, period):
    headers = auth(role="admin")

    response = client.get(
        f"{URL}?period={period}&from=2026-01-01&to=2026-12-31", headers=headers
    )

    assert response.status_code == 200
    _, params = movement_query(fake_db)
    assert params[0] == period
    assert params[1] == date(2026, 1, 1)
    assert params[2] == date(2027, 1, 1)  # `to` is inclusive


def test_member_sees_only_their_orgs_order_movements(client, auth, fake_db):
    headers = auth(role="member", org_id="org-3")

    client.get(f"{URL}?from=2026-01-01&to=2026-01-31", headers=headers)

    sql, params = movement_query(fake_db)
    assert "(m.order_id is null or o.org_id = %s)" in sql
    assert params[-1] == "org-3"


def test_admin_sees_all_movements(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-3")

    client.get(f"{URL}?from=2026-01-01&to=2026-01-31", headers=headers)

    sql, params = movement_query(fake_db)
    assert "o.org_id" not in sql
    assert "org-3" not in params


def test_item_filter(client, auth, fake_db):
    headers = auth(role="admin")

    client.get(f"{URL}?item_id=item-9", headers=headers)

    sql, params = movement_query(fake_db)
    assert "and m.inventory_item_id = %s" in sql
    assert params[-1] == "item-9"


def test_defaults_to_month_from_start_of_year(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["movement_rows"] = [
        {"period_start": "2026-11-01", "disposition": "shipped", "quantity": 5}
    ]

    data = client.get(URL, headers=headers).get_json()["data"]

    assert data["period"] == "month"
    assert data["from"] == date.today().replace(month=1, day=1).isoformat()
    assert data["to"] == date.today().isoformat()
    assert data["totals"]["shipped"] == 5


@pytest.mark.parametrize(
    "query",
    ["period=day", "from=01/01/2026", "to=tomorrow",
     "from=2026-02-01&to=2026-01-01"],
    ids=["bad-period", "bad-from", "bad-to", "to-before-from"],
)
def test_bad_input_is_rejected(client, auth, fake_db, query):
    headers = auth(role="admin")

    response = client.get(f"{URL}?{query}", headers=headers)

    assert response.status_code == 400


def test_report_returns_503_when_database_is_down(client, auth, fake_db):
    headers = auth(role="admin")
    fake_db["query_raise_on"] = "inventory_movements"
    fake_db["query_raise"] = psycopg.OperationalError("down")

    assert client.get(URL, headers=headers).status_code == 503
