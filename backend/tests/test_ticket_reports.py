"""Tests for the ticket statistics and export (C6, TKT-010/011/012/013).

The daily open / being-worked averages are checked against a hand-computed
fixture, as #20's acceptance criteria ask. Also covers the open-ticket
summary, problems per period with average days to close, the CSV export
(spreadsheet-safe, BOM, filters reused from the C5 ticket query), org
scoping, auth, bad input, and the database-unreachable path.
"""

import csv
import io
from datetime import date, datetime, timezone

import psycopg
import pytest

import app as app_module


def utc(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def ticket_query(fake_db, table):
    return next(
        (sql, params)
        for sql, params in fake_db["query_calls"]
        if table in sql.lower()
    )


# --- TKT-012: daily open / being-worked averages (hand-computed fixture) ------

# Range 2026-11-01 .. 2026-11-04. Status at the END of each day (UTC):
#   ticket A: open 11-01 10:00, in progress 11-02 09:00, closed 11-03 12:00
#   ticket B: open 11-02 23:30 and stays open
#   ticket C: open 10-30 (before the range), in progress 11-04 08:00
#
#   day     A            B     C            open  in progress
#   11-01   open         -     open         2     0
#   11-02   in progress  open  open         2     1
#   11-03   closed       open  open         2     0
#   11-04   closed       open  in progress  1     1
#   average                                 1.75  0.5
HISTORY_FIXTURE = [
    {"ticket_id": "C", "to_status": "open", "changed_at": utc("2026-10-30T15:00:00")},
    {"ticket_id": "A", "to_status": "open", "changed_at": utc("2026-11-01T10:00:00")},
    {"ticket_id": "A", "to_status": "in_progress", "changed_at": utc("2026-11-02T09:00:00")},
    {"ticket_id": "B", "to_status": "open", "changed_at": utc("2026-11-02T23:30:00")},
    {"ticket_id": "A", "to_status": "closed", "changed_at": utc("2026-11-03T12:00:00")},
    {"ticket_id": "C", "to_status": "in_progress", "changed_at": utc("2026-11-04T08:00:00")},
]


def test_daily_counts_match_the_hand_computed_fixture():
    result = app_module.build_daily_ticket_counts(
        HISTORY_FIXTURE, date(2026, 11, 1), date(2026, 11, 4)
    )

    assert [(d["date"], d["open"], d["in_progress"]) for d in result["days"]] == [
        ("2026-11-01", 2, 0),
        ("2026-11-02", 2, 1),
        ("2026-11-03", 2, 0),
        ("2026-11-04", 1, 1),
    ]
    assert result["average_open"] == 1.75
    assert result["average_in_progress"] == 0.5


def test_daily_counts_ignore_order_and_treat_resolved_as_closed():
    history = list(reversed(HISTORY_FIXTURE))
    history[0] = {**history[0]}  # C -> in_progress stays as is
    history.append(
        {"ticket_id": "B", "to_status": "resolved", "changed_at": utc("2026-11-04T01:00:00")}
    )

    result = app_module.build_daily_ticket_counts(
        history, date(2026, 11, 4), date(2026, 11, 4)
    )

    assert result["days"] == [{"date": "2026-11-04", "open": 0, "in_progress": 1}]


def test_daily_counts_with_no_tickets():
    result = app_module.build_daily_ticket_counts([], date(2026, 1, 1), date(2026, 1, 3))

    assert result["average_open"] == 0
    assert len(result["days"]) == 3


def test_daily_status_endpoint(client, auth, fake_db):
    headers = auth(role="member", org_id="org-4")
    fake_db["ticket_history_rows"] = HISTORY_FIXTURE

    response = client.get(
        "/api/reports/tickets/daily-status?from=2026-11-01&to=2026-11-04",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["average_open"] == 1.75
    assert data["average_in_progress"] == 0.5
    sql, params = ticket_query(fake_db, "ticket_status_history")
    assert params == ("org-4", utc("2026-11-05T00:00:00"))


@pytest.mark.parametrize(
    "query",
    ["from=2026-02-01&to=2026-01-01", "from=nope", "from=2024-01-01&to=2026-01-01"],
    ids=["backwards", "bad-date", "too-long"],
)
def test_daily_status_rejects_bad_ranges(client, auth, fake_db, query):
    headers = auth(role="member")

    response = client.get(f"/api/reports/tickets/daily-status?{query}", headers=headers)

    assert response.status_code == 400


# --- TKT-010: open-ticket summary ---------------------------------------------


def test_open_summary_counts_by_priority_and_type(client, auth, fake_db):
    headers = auth(role="member", org_id="org-2")
    fake_db["ticket_rows"] = [
        {"status": "open", "priority": "high", "problem_type": "Inventory shortage",
         "ticket_count": 3, "oldest_reported_on": "2026-11-20"},
        {"status": "in_progress", "priority": "high", "problem_type": "Damaged shipment box",
         "ticket_count": 1, "oldest_reported_on": "2026-11-02"},
        {"status": "open", "priority": "low", "problem_type": "Damaged shipment box",
         "ticket_count": 4, "oldest_reported_on": "2026-11-25"},
    ]

    data = client.get(
        "/api/reports/tickets/open-summary", headers=headers
    ).get_json()["data"]

    assert data["totals"] == {"open": 7, "in_progress": 1, "total": 8}
    by_priority = {row["priority"]: row for row in data["by_priority"]}
    assert [row["priority"] for row in data["by_priority"]] == [
        "urgent", "high", "medium", "low",
    ]
    assert by_priority["high"] == {"priority": "high", "open": 3, "in_progress": 1, "total": 4}
    assert data["by_problem_type"][0] == {
        "problem_type": "Damaged shipment box", "open": 4, "in_progress": 1, "total": 5,
    }
    assert data["oldest_reported_on"] == "2026-11-02"
    sql, params = ticket_query(fake_db, "trouble_tickets")
    assert "status in ('open', 'in_progress')" in sql
    assert params == ("org-2",)


def test_open_summary_when_nothing_is_open(client, auth, fake_db):
    headers = auth(role="member")

    data = client.get(
        "/api/reports/tickets/open-summary", headers=headers
    ).get_json()["data"]

    assert data["totals"]["total"] == 0
    assert data["oldest_reported_on"] is None


# --- TKT-011: problems per period, average days to close ----------------------


def test_problem_periods_and_average_days_to_close():
    rows = [
        {"period_start": "2026-10-01", "problem_type": "Shortage",
         "reported": 2, "closed": 2, "days_to_close": 6},
        {"period_start": "2026-11-01", "problem_type": "Damage",
         "reported": 3, "closed": 1, "days_to_close": 4},
        {"period_start": "2026-11-01", "problem_type": "Shortage",
         "reported": 1, "closed": 0, "days_to_close": None},
    ]

    summary, totals = app_module.build_ticket_problem_periods(rows, "month")

    assert summary[0]["period_end"] == "2026-10-31"
    assert summary[0]["average_days_to_close"] == 3.0
    assert summary[1]["reported"] == 4
    assert summary[1]["closed"] == 1
    assert summary[1]["average_days_to_close"] == 4.0
    assert summary[1]["by_problem_type"][0]["problem_type"] == "Damage"
    assert summary[1]["by_problem_type"][1]["average_days_to_close"] is None
    # (6 + 4) days over 3 closed tickets
    assert totals == {"reported": 6, "closed": 3, "average_days_to_close": 3.3}


def test_problems_endpoint_passes_period_and_range(client, auth, fake_db):
    headers = auth(role="admin", org_id="org-8")

    response = client.get(
        "/api/reports/tickets/problems?period=week&from=2026-11-01&to=2026-11-30",
        headers=headers,
    )

    assert response.status_code == 200
    _, params = ticket_query(fake_db, "trouble_tickets")
    assert params == ("week", "org-8", date(2026, 11, 1), date(2026, 11, 30))


@pytest.mark.parametrize("query", ["period=day", "from=11/01/2026"])
def test_problems_endpoint_rejects_bad_input(client, auth, fake_db, query):
    headers = auth(role="member")

    response = client.get(f"/api/reports/tickets/problems?{query}", headers=headers)

    assert response.status_code == 400


# --- TKT-013: CSV export ------------------------------------------------------


def ticket_row(**overrides):
    row = {
        "ticket_number": 101,
        "status": "resolved",
        "priority": "high",
        "problem_type": "Inventory shortage",
        "title": "Short on vanilla, pints",
        "description": 'Customer said "urgent"\nline two',
        "reporter_kind": "customer",
        "reporter_name": "Ana Núñez",
        "customer_name": "Harbor Ice Cream",
        "order_number": 2001,
        "tracking_number": None,
        "source_module": "manual",
        "reported_on": date(2026, 11, 1),
        "detected_on": None,
        "resolved_at": utc("2026-11-03T22:00:00"),
        "resolution": "=HYPERLINK(\"http://evil\")",
    }
    row.update(overrides)
    return row


def test_csv_opens_as_a_spreadsheet():
    text = app_module.build_tickets_csv([ticket_row()])

    assert text.startswith("﻿")  # Excel reads it as UTF-8
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    header, line = rows
    assert header[:4] == ["Ticket", "Status", "Priority", "Problem type"]
    record = dict(zip(header, line))
    assert record["Status"] == "closed"  # resolved is shown as closed
    assert record["Description"] == 'Customer said "urgent"\nline two'
    assert record["Reported by"] == "Ana Núñez"
    assert record["Reported on"] == "2026-11-01"
    assert record["Resolved on"] == "2026-11-03"
    assert record["Tracking number"] == ""
    # Formula injection is neutralised.
    assert record["Resolution"].startswith("'=")


def test_export_endpoint_reuses_the_ticket_filters(client, auth, fake_db):
    headers = auth(role="member", org_id="org-3")
    fake_db["ticket_rows"] = [ticket_row()]

    response = client.get(
        "/api/reports/tickets/export.csv?status=open&problem_type=Inventory%20shortage",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.get_data(as_text=True).count("\r\n") == 2
    sql, params = ticket_query(fake_db, "trouble_tickets")
    assert "t.org_id = %s" in sql
    assert params[0] == "org-3"


def test_export_rejects_bad_filters(client, auth, fake_db):
    headers = auth(role="member")

    response = client.get(
        "/api/reports/tickets/export.csv?status=nope", headers=headers
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Choose a valid status"


# --- Auth and database --------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/api/reports/tickets/open-summary",
        "/api/reports/tickets/problems",
        "/api/reports/tickets/daily-status",
        "/api/reports/tickets/export.csv",
    ],
)
def test_ticket_reports_require_login(client, fake_db, path):
    assert client.get(path).status_code == 401


@pytest.mark.parametrize(
    "path,table",
    [
        ("/api/reports/tickets/open-summary", "trouble_tickets"),
        ("/api/reports/tickets/problems", "trouble_tickets"),
        ("/api/reports/tickets/daily-status", "ticket_status_history"),
        ("/api/reports/tickets/export.csv", "trouble_tickets"),
    ],
)
def test_ticket_reports_return_503_when_database_is_down(
    client, auth, fake_db, path, table
):
    headers = auth(role="member")
    fake_db["query_raise_on"] = table
    fake_db["query_raise"] = psycopg.OperationalError("down")

    assert client.get(path, headers=headers).status_code == 503
