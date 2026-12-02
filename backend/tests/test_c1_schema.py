"""Opt-in verification of the C1 schema migration.

The rest of the suite is fully offline (see ``conftest.py``), so this module
skips unless ``TEST_DATABASE_URL`` points at a throwaway Postgres. It applies
the baseline schema, the C1 forward migration and the C1 rollback to that
database and runs the same SQL assertions as
``backend/db/verify/verify_c1_schema.sh``.

Run it with::

    docker compose up -d db
    docker compose exec -T db createdb -U ice_track ice_track_c1_test
    cd backend
    TEST_DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track_c1_test \\
      python -m pytest tests/test_c1_schema.py -v

The database name must look like a throwaway — the module refuses to run
against anything else, because it drops and recreates schema objects.
"""

import os
import pathlib
import re

import pytest

psycopg = pytest.importorskip("psycopg")

BACKEND_ROOT = pathlib.Path(__file__).resolve().parents[1]
INIT_DIR = BACKEND_ROOT / "db" / "init"
DOWN_DIR = BACKEND_ROOT / "db" / "down"
VERIFY_DIR = BACKEND_ROOT / "db" / "verify"

BASELINE = INIT_DIR / "01_schema.sql"
FORWARD = INIT_DIR / "02_20261202_c1_schema_expansion.sql"
ROLLBACK = DOWN_DIR / "02_20261202_c1_schema_expansion.down.sql"
ASSERTIONS = VERIFY_DIR / "c1_assertions.sql"
ROLLBACK_ASSERTIONS = VERIFY_DIR / "c1_rollback_assertions.sql"

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set TEST_DATABASE_URL to run the C1 schema check against a real Postgres",
)


def _database_name(url: str) -> str:
    """Pull the database name out of a Postgres URL."""
    return url.rsplit("/", 1)[-1].split("?", 1)[0]


def _run_script(conn, path: pathlib.Path) -> None:
    """Apply one .sql file. The script owns its transaction."""
    conn.execute(path.read_text())


@pytest.fixture()
def test_db():
    """A scratch database that already carries the baseline schema."""
    url = TEST_DATABASE_URL
    name = _database_name(url)

    if not re.fullmatch(r"ice_track_.*_test", name):
        pytest.fail(
            f"refusing to run against database {name!r} — "
            "the name must match ice_track_.*_test"
        )

    with psycopg.connect(url, autocommit=True) as conn:
        # Start from a known state: drop the schema objects the baseline
        # creates, so a failed earlier run cannot leak into this one.
        conn.execute("drop schema if exists public cascade")
        conn.execute("create schema public")
        _run_script(conn, BASELINE)
        yield conn


def test_c1_migration_applies_and_rollback_restores_baseline(test_db):
    """AC1-AC6: apply, assert, roll back, assert, re-apply, assert."""
    conn = test_db

    # The forward migration applies cleanly on top of the baseline.
    _run_script(conn, FORWARD)

    # AC2-AC5: customer addresses and status, inventory history, the
    # available/committed split, and planned-receipt conversion.
    _run_script(conn, ASSERTIONS)

    # AC6: the rollback restores the baseline schema.
    _run_script(conn, ROLLBACK)
    _run_script(conn, ROLLBACK_ASSERTIONS)

    # The migration applies again over the rolled-back database.
    _run_script(conn, FORWARD)
    _run_script(conn, ASSERTIONS)
