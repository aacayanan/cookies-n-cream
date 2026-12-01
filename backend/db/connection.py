"""Thin Postgres access seam (psycopg 3).

app.py calls only query() and transaction() here; tests monkeypatch those
two functions, which keeps the suite offline and dependency-free. One
connection per statement — no pool, fine at this app's scale (multi-
statement writes go through transaction()).
"""

import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


def database_url() -> str | None:
    return os.getenv("DATABASE_URL") or None


def get_connection():
    url = database_url()
    if not url:
        raise psycopg.OperationalError("DATABASE_URL is not configured")
    return psycopg.connect(url, row_factory=dict_row)


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Run one statement, commit, and return rows as dicts."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
    return list(rows)


@contextmanager
def transaction():
    """Yield a cursor; commit on success, roll back on any exception."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                yield cur
    finally:
        conn.close()
