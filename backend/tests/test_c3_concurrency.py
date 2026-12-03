"""Opt-in atomicity test for C3 stock reservations (ORD-010).

The rest of the suite is fully offline, so this module skips unless
``TEST_DATABASE_URL`` points at a throwaway Postgres. It applies the baseline
and the C1/C4/C3 migrations, then fires two simultaneous reservations of 7
units against 10 available. The conditional UPDATE takes the row lock and
re-evaluates its predicate, so exactly one reservation may succeed.

Run it with::

    docker compose up -d db
    docker compose exec -T db createdb -U ice_track ice_track_c3_test
    cd backend
    TEST_DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track_c3_test \\
      python -m pytest tests/test_c3_concurrency.py -v
"""

import os
import pathlib
import re
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

psycopg = pytest.importorskip("psycopg")

BACKEND_ROOT = pathlib.Path(__file__).resolve().parents[1]
INIT_DIR = BACKEND_ROOT / "db" / "init"

BASELINE = INIT_DIR / "01_schema.sql"
C1 = INIT_DIR / "02_20261202_c1_schema_expansion.sql"
C4 = INIT_DIR / "03_20261202_c4_shipments.sql"
C3 = INIT_DIR / "04_20261202_c3_orders.sql"

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set TEST_DATABASE_URL to run the C3 concurrency check",
)

# The exact predicate C3 reserves stock with (see the C1 schema comment and
# backend/app.py::_reserve_lines).
RESERVE_SQL = """
    update public.inventory_items
       set quantity_committed = quantity_committed + %s
     where id = %s
       and quantity_on_hand - quantity_committed >= %s
    returning quantity_committed
"""


def _database_name(url: str) -> str:
    return url.rsplit("/", 1)[-1].split("?", 1)[0]


def _run_script(conn, path: pathlib.Path) -> None:
    conn.execute(path.read_text())


@pytest.fixture()
def test_db():
    """A scratch database carrying the baseline and the C1/C4/C3 migrations."""
    url = TEST_DATABASE_URL
    name = _database_name(url)
    if not re.fullmatch(r"ice_track_.*_test", name):
        pytest.fail(
            f"refusing to run against database {name!r} — "
            "the name must match ice_track_.*_test"
        )

    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("drop schema if exists public cascade")
        conn.execute("create schema public")
        for path in (BASELINE, C1, C4, C3):
            _run_script(conn, path)
        yield conn


def _seed_item(conn, on_hand: int) -> str:
    """One organization, actor, customer and inventory item with stock."""
    run = os.urandom(4).hex()
    org_id = conn.execute(
        "insert into public.organizations (name) values (%s) returning id",
        (f"C3 Concurrency Org {run}",),
    ).fetchone()[0]
    user_id = conn.execute(
        "insert into public.users (email, password_hash) values (%s, %s) returning id",
        (f"c3-concurrency-{run}@example.test", "not-a-real-hash"),
    ).fetchone()[0]
    conn.execute(
        """
        insert into public.profiles (id, org_id, full_name, role)
        values (%s, %s, 'C3 Concurrency Actor', 'admin')
        """,
        (user_id, org_id),
    )
    flavor_id = conn.execute(
        "insert into public.product_flavors (name) values (%s) returning id",
        (f"C3 Flavor {run}",),
    ).fetchone()[0]
    size_id = conn.execute(
        "insert into public.container_sizes (name) values (%s) returning id",
        (f"C3 Size {run}",),
    ).fetchone()[0]
    customer_id = conn.execute(
        "insert into public.customers (org_id, name, status) values (%s, %s, 'ok') returning id",
        (org_id, "C3 Concurrency Creamery"),
    ).fetchone()[0]
    item_id = conn.execute(
        """
        insert into public.inventory_items
            (sku, name, quantity_on_hand, unit_price, flavor_id, container_size_id)
        values (%s, %s, %s, 25.00, %s, %s)
        returning id
        """,
        (f"C3-CONC-{run}", "C3 Concurrency Case", on_hand, flavor_id, size_id),
    ).fetchone()[0]
    conn.execute(
        """
        insert into public.orders (org_id, customer_id, status)
        values (%s, %s, 'processing')
        """,
        (org_id, customer_id),
    )
    return str(item_id)


def _reserve(url: str, item_id: str, quantity: int, barrier: threading.Barrier) -> bool:
    """Attempt one reservation in its own connection; True when it took stock."""
    with psycopg.connect(url) as conn:
        barrier.wait()
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(RESERVE_SQL, (quantity, item_id, quantity))
                return cur.fetchone() is not None


def test_two_concurrent_reservations_cannot_both_take_the_same_stock(test_db):
    item_id = _seed_item(test_db, on_hand=10)
    barrier = threading.Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: _reserve(TEST_DATABASE_URL, item_id, 7, barrier),
                range(2),
            )
        )

    # Exactly one of the two 7-unit reservations fits in 10 available units.
    assert sorted(results) == [False, True]

    committed, available = test_db.execute(
        """
        select quantity_committed, quantity_available
        from public.inventory_items
        where id = %s
        """,
        (item_id,),
    ).fetchone()
    assert committed == 7
    assert available == 3


def test_sequential_reservations_never_exceed_on_hand(test_db):
    item_id = _seed_item(test_db, on_hand=10)

    with psycopg.connect(TEST_DATABASE_URL) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(RESERVE_SQL, (7, item_id, 7))
                assert cur.fetchone() is not None

    with psycopg.connect(TEST_DATABASE_URL) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(RESERVE_SQL, (7, item_id, 7))
                assert cur.fetchone() is None

    committed, available = test_db.execute(
        """
        select quantity_committed, quantity_available
        from public.inventory_items
        where id = %s
        """,
        (item_id,),
    ).fetchone()
    assert (committed, available) == (7, 3)
