"""Reset the database and load the ICE TRACK demo dataset.

One command does the whole thing:

    docker compose run --rm --build backend python db/seed_demo.py

or, from the repository root:

    make demo

It drops and recreates the ``public`` schema, applies every forward migration
in ``backend/db/init/`` in filename order, then writes the deterministic
dataset from ``db.demo_data`` in one transaction. The result is a fresh,
"lived-in" six-month demo: three branch organizations, a shared product
catalogue with per-location shipping prices, orders, shipments, payments,
inventory movements and trouble tickets.

Safety:
  * the database must be reachable, or the script fails loudly after waiting;
  * a non-local DATABASE_URL is refused unless ``--allow-remote`` (or
    ``SEED_ALLOW_REMOTE=1``) is passed, because this script destroys data;
  * the whole seed is one transaction, so a failure leaves an empty schema
    plus a clear error rather than a half-populated one.

Environment:
  SEED_ADMIN_PASSWORD   admin password for the demo accounts (default dev-admin-123)
  SEED_MEMBER_PASSWORD  member password for the demo accounts (default dev-member-123)
  SEED_SEED             RNG seed (default from db.demo_data)
  SEED_WAIT_SECONDS     how long to wait for the database (default 45)
"""

import argparse
import os
import sys
import time
from datetime import date, datetime, time as daytime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"
    )
)

import psycopg  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

import auth_store  # noqa: E402
import db  # noqa: E402
from db import demo_data  # noqa: E402
from psycopg.types.json import Jsonb  # noqa: E402

BACKEND_ROOT = Path(__file__).resolve().parent.parent
INIT_DIR = BACKEND_ROOT / "db" / "init"

LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1", "db"}

ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "dev-admin-123")
MEMBER_PASSWORD = os.getenv("SEED_MEMBER_PASSWORD", "dev-member-123")

ORDERS_START = 1040
TICKETS_START = 280

INSERT_COLUMNS = {
    "organizations": ("id", "name", "created_at", "updated_at"),
    "users": ("id", "email", "created_at"),
    "profiles": (
        "id", "org_id", "full_name", "role", "is_active", "created_at", "updated_at",
    ),
    "invitations": (
        "id", "org_id", "email", "role", "token_hash", "expires_at",
        "accepted_at", "invited_by", "created_at",
    ),
    "regions": (
        "id", "name", "description", "sort_order", "is_active", "created_by",
        "created_at", "updated_at",
    ),
    "product_flavors": (
        "id", "name", "description", "image_key", "sort_order", "is_active",
        "created_by", "created_at", "updated_at",
    ),
    "container_sizes": (
        "id", "name", "description", "sort_order", "is_active", "created_by",
        "created_at", "updated_at",
    ),
    "inventory_items": (
        "id", "sku", "name", "description", "category", "quantity_on_hand",
        "quantity_committed", "reorder_level", "unit_price", "is_active",
        "flavor_id", "container_size_id", "created_by", "created_at", "updated_at",
    ),
    "customers": (
        "id", "org_id", "name", "email", "phone", "notes", "status",
        "created_by", "created_at", "updated_at",
    ),
    "customer_addresses": (
        "id", "customer_id", "kind", "address_line_1", "address_line_2",
        "city", "state", "postal_code", "region_id", "created_by",
        "created_at", "updated_at",
    ),
    "shipping_methods": (
        "id", "org_id", "region_id", "name", "shipping_type", "description",
        "is_active", "created_by", "created_at", "updated_at",
    ),
    "shipping_vendors": (
        "id", "org_id", "region_id", "name", "shipping_type", "rating",
        "is_active", "created_by", "created_at", "updated_at",
    ),
    "shipping_rates": (
        "id", "org_id", "shipping_vendor_id", "shipping_method_id", "region_id",
        "rate", "effective_from", "is_active", "created_by", "created_at",
        "updated_at",
    ),
    "ticket_typical_problems": ("id", "org_id", "name"),
    "ticket_recommended_actions": ("id", "problem_id", "action"),
    "orders": (
        "id", "org_id", "customer_id", "status", "notes",
        "requested_shipping_type", "requested_receipt_date",
        "expected_ship_date", "subtotal_amount", "shipping_cost",
        "billed_shipping_amount", "shipping_adjustment_amount",
        "total_amount", "payment_received_at", "created_by", "created_at",
        "updated_at",
    ),
    "order_items": (
        "id", "order_id", "inventory_item_id", "quantity", "unit_price",
        "created_at", "updated_at",
    ),
    "inventory_reservations": (
        "id", "order_id", "order_item_id", "inventory_item_id", "quantity",
        "consumed_quantity", "status", "released_at", "created_at", "updated_at",
    ),
    "planned_receipts": (
        "id", "inventory_item_id", "expected_date", "expected_quantity",
        "received_quantity", "status", "received_at", "notes", "created_by",
        "created_at", "updated_at",
    ),
    "shipments": (
        "id", "org_id", "order_id", "carrier", "tracking_number", "status",
        "shipped_at", "estimated_delivery_date", "delivered_at",
        "destination_address_id", "destination_address_line_1",
        "destination_address_line_2", "destination_city",
        "destination_state", "destination_postal_code",
        "destination_region_id", "shipping_cost", "payment_received_at",
        "reshipment_of_shipment_id", "created_by", "created_at", "updated_at",
    ),
    "shipment_boxes": (
        "id", "shipment_id", "box_number", "shipping_method_id",
        "shipping_vendor_id", "shipping_cost", "notes", "created_by",
        "created_at", "updated_at",
    ),
    "shipment_box_items": (
        "id", "shipment_box_id", "order_item_id", "quantity", "created_at",
        "updated_at",
    ),
    "shipment_events": (
        "id", "shipment_id", "status", "location", "notes", "occurred_at",
        "created_by", "created_at",
    ),
    "shipment_loss_damage": (
        "id", "shipment_id", "shipment_box_id", "problem_type", "description",
        "shipping_vendor_id", "cost", "ticket_id", "reported_by",
        "reported_at", "created_at", "updated_at",
    ),
    "order_payments": (
        "id", "order_id", "amount", "received_on", "notes", "recorded_by",
        "created_at",
    ),
    "trouble_tickets": (
        "id", "org_id", "order_id", "shipment_id", "title", "description",
        "priority", "status", "created_by", "assigned_to", "resolved_at",
        "created_at", "updated_at", "reporter_kind", "reporter_name",
        "customer_id", "problem_type", "typical_problem_id", "reported_on",
        "detected_on", "resolution", "source_module", "inventory_movement_id",
        "shortage_lines",
    ),
    "help_content": (
        "org_id", "help_key", "body", "updated_by", "created_at", "updated_at",
    ),
    "value_list_items": (
        "org_id", "list_key", "value", "sort_order", "updated_by", "created_at",
    ),
    "validation_settings": (
        "org_id", "setting_key", "value", "updated_by", "created_at",
        "updated_at",
    ),
}


def _fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def _check_database_url(allow_remote: bool) -> str:
    url = db.database_url()
    if not url:
        _fail(
            "DATABASE_URL is not set. Copy backend/.env.example to backend/.env "
            "or run this through docker compose (which sets it for the backend "
            "service)."
        )
    host = urlparse(url).hostname or ""
    if host not in LOCAL_HOSTS and not (
        allow_remote or os.getenv("SEED_ALLOW_REMOTE") == "1"
    ):
        _fail(
            f"DATABASE_URL points at {host!r}, which is not a local database. "
            "This command drops and recreates the public schema. Re-run with "
            "--allow-remote if you are certain that is the demo database."
        )
    return url


def _connect(url: str):
    wait_seconds = int(os.getenv("SEED_WAIT_SECONDS", "45"))
    deadline = time.monotonic() + wait_seconds
    printed = False
    while True:
        try:
            return psycopg.connect(url, row_factory=dict_row, autocommit=True)
        except psycopg.OperationalError as exc:
            if time.monotonic() >= deadline:
                _fail(
                    f"Database is unreachable after {wait_seconds}s: {exc}. "
                    "Start it with `docker compose up -d --wait db`."
                )
            if not printed:
                print(
                    f"Waiting for the database at {url.split('@')[-1]} ...",
                    flush=True,
                )
                printed = True
            time.sleep(1)


def _apply_schema(conn) -> None:
    files = sorted(INIT_DIR.glob("*.sql"))
    if not files or files[0].name != "01_schema.sql":
        _fail(f"No baseline migration found in {INIT_DIR}")
    print(f"Resetting schema and applying {len(files)} migrations ...")
    with conn.cursor() as cur:
        cur.execute("drop schema if exists public cascade")
        cur.execute("create schema public")
        for path in files:
            try:
                cur.execute(path.read_text())
            except Exception as exc:  # noqa: BLE001 - report the exact file
                _fail(f"Migration {path.name} failed: {exc}")
    print("Schema ready.")


def _insert(cur, table: str, rows: list[dict]) -> None:
    rows = [row for row in rows if row is not None]
    if not rows:
        return
    columns = INSERT_COLUMNS[table]
    placeholders = ", ".join(["%s"] * len(columns))
    sql = (
        f"insert into public.{table} ({', '.join(columns)}) "
        f"values ({placeholders})"
    )
    cur.executemany(sql, [tuple(row[column] for column in columns) for row in rows])


def _insert_tickets(cur, rows: list[dict]) -> None:
    """Tickets carry a jsonb column, so they are wrapped per row."""
    columns = INSERT_COLUMNS["trouble_tickets"]
    placeholders = ", ".join(["%s"] * len(columns))
    sql = (
        f"insert into public.trouble_tickets ({', '.join(columns)}) "
        f"values ({placeholders})"
    )
    values = []
    for row in rows:
        values.append(tuple(
            Jsonb(row[column])
            if column == "shortage_lines" and row[column] is not None
            else row[column]
            for column in columns
        ))
    cur.executemany(sql, values)


def _apply_movements(cur, movements: list[dict], primary_member_id: str) -> None:
    """Write the ledger through the sanctioned function, then backdate it.

    ``apply_inventory_movement`` is the only supported way to change stock:
    it locks the item, refuses a negative balance, and writes the actor/time
    history. Its occurred_at is ``now()`` by design, so the demo backdates the
    row afterwards to keep the six-month timeline honest.
    """
    statement = """
        select (public.apply_inventory_movement(
            %s::uuid, %s::public.inventory_movement_type, %s,
            %s::public.inventory_disposition, %s::uuid, %s::uuid, %s::uuid, %s
        )).id as movement_id
    """
    for movement in sorted(movements, key=lambda row: (row["occurred_at"], row["key"])):
        cur.execute(
            statement,
            (
                movement["inventory_item_id"],
                movement["movement_type"],
                movement["quantity_delta"],
                movement["disposition"],
                movement["created_by"],
                movement["order_id"],
                movement["planned_receipt_id"],
                movement["notes"],
            ),
        )
        movement_id = cur.fetchone()["movement_id"]
        cur.execute(
            """
            update public.inventory_movements
               set occurred_at = %s, created_at = %s
             where id = %s
            """,
            (movement["occurred_at"], movement["occurred_at"], movement_id),
        )
        ticket_plan = movement.get("ticket_plan")
        if not ticket_plan:
            continue
        status = ticket_plan["status"]
        resolved_at = None
        resolution = None
        if status == "closed":
            resolved_on = ticket_plan["resolved_on"]
            resolved_at = datetime.combine(
                resolved_on, daytime(15, 0), tzinfo=timezone.utc
            )
            resolved_at = min(
                resolved_at, datetime.now(timezone.utc) - timedelta(minutes=5)
            )
            if resolved_at <= movement["occurred_at"]:
                resolved_at = movement["occurred_at"] + timedelta(hours=1)
            resolution = ticket_plan["resolution"]
        cur.execute(
            """
            update public.trouble_tickets
               set reported_on = %s,
                   detected_on = %s,
                   created_at = %s,
                   updated_at = %s,
                   priority = %s,
                   status = %s::public.ticket_status,
                   assigned_to = %s,
                   resolution = %s,
                   resolved_at = %s
             where inventory_movement_id = %s
            """,
            (
                movement["occurred_at"].date(),
                movement["occurred_at"].date(),
                movement["occurred_at"],
                resolved_at or movement["occurred_at"],
                ticket_plan["priority"],
                status,
                primary_member_id,
                resolution,
                resolved_at,
                movement_id,
            ),
        )


def _rebuild_ticket_history(cur) -> None:
    """Status history that matches the generated lifecycle (TKT-012).

    The trigger recorded the insert-time status; the demo replaces those rows
    with a realistic open -> being worked -> closed progression so the daily
    status report has six months of shape instead of one day of noise.
    """
    cur.execute("delete from public.ticket_status_history")
    cur.execute(
        """
        insert into public.ticket_status_history
            (ticket_id, org_id, from_status, to_status, changed_at)
        select id, org_id, null, 'open',
               reported_on::timestamp at time zone 'UTC'
          from public.trouble_tickets
        """
    )
    cur.execute(
        """
        insert into public.ticket_status_history
            (ticket_id, org_id, from_status, to_status, changed_at)
        select id, org_id, 'open', 'in_progress',
               greatest(
                 reported_on::timestamp at time zone 'UTC' + interval '1 hour',
                 least(
                   coalesce(resolved_at, now()),
                   reported_on::timestamp at time zone 'UTC' + interval '2 days'
                 )
               )
          from public.trouble_tickets
         where status <> 'open'
        """
    )
    cur.execute(
        """
        insert into public.ticket_status_history
            (ticket_id, org_id, from_status, to_status, changed_at)
        select id, org_id, 'in_progress', 'closed', resolved_at
          from public.trouble_tickets
         where status = 'closed' and resolved_at is not null
        """
    )


def _seed(cur, plan: dict) -> None:
    # Identity columns start at a number that reads like a business with a
    # history, and must be set before the rows are inserted.
    cur.execute(
        f"alter table public.orders alter column order_number restart with {ORDERS_START}"
    )
    cur.execute(
        f"alter table public.trouble_tickets alter column ticket_number "
        f"restart with {TICKETS_START}"
    )

    passwords = {
        demo_data.ADMIN_PASSWORD_KEY: auth_store.hash_password(ADMIN_PASSWORD),
        demo_data.MEMBER_PASSWORD_KEY: auth_store.hash_password(MEMBER_PASSWORD),
    }
    print("Writing organizations, people and reference data ...")
    _insert(cur, "organizations", plan["organizations"])

    # Insert users with the hashed password in place of the key.
    cur.executemany(
        "insert into public.users (id, email, password_hash, created_at) "
        "values (%s, %s, %s, %s)",
        [
            (
                user["id"], user["email"],
                passwords[user["password_key"]], user["created_at"],
            )
            for user in plan["users"]
        ],
    )
    _insert(cur, "profiles", plan["profiles"])
    _insert(cur, "invitations", plan["invitations"])
    _insert(cur, "regions", plan["regions"])
    _insert(cur, "product_flavors", plan["product_flavors"])
    _insert(cur, "container_sizes", plan["container_sizes"])
    # Insert at zero committed stock; the ledger and reservation totals set the
    # final counters after the movements, keeping `committed <= on_hand` true
    # throughout the write.
    _insert(
        cur,
        "inventory_items",
        [dict(row, quantity_committed=0) for row in plan["inventory_items"]],
    )
    _insert(cur, "customers", plan["customers"])
    _insert(cur, "customer_addresses", plan["customer_addresses"])
    _insert(cur, "shipping_methods", plan["shipping_methods"])
    _insert(cur, "shipping_vendors", plan["shipping_vendors"])
    _insert(cur, "shipping_rates", plan["shipping_rates"])
    _insert(cur, "ticket_typical_problems", plan["ticket_typical_problems"])
    _insert(cur, "ticket_recommended_actions", plan["ticket_recommended_actions"])

    print("Writing orders, shipments and payments ...")
    _insert(cur, "orders", plan["orders"])
    _insert(cur, "order_items", plan["order_items"])
    _insert(cur, "inventory_reservations", plan["inventory_reservations"])
    _insert(cur, "planned_receipts", plan["planned_receipts"])
    _insert(cur, "shipments", plan["shipments"])
    _insert(cur, "shipment_boxes", plan["shipment_boxes"])
    _insert(cur, "shipment_box_items", plan["shipment_box_items"])
    _insert(cur, "shipment_events", plan["shipment_events"])
    _insert(cur, "order_payments", plan["order_payments"])

    # Tickets before loss/damage rows, because those rows point at a ticket.
    tickets = sorted(plan["trouble_tickets"], key=lambda row: row["created_at"])
    _insert_tickets(cur, tickets)
    _insert(cur, "shipment_loss_damage", plan["shipment_loss_damage"])

    print(
        f"Writing {len(plan['inventory_movements'])} inventory movements "
        "through apply_inventory_movement() ..."
    )
    primary_member = next(
        row for row in plan["profiles"]
        if row["org_id"] == plan["organizations"][0]["id"]
        and row["role"] == "member" and row["is_active"]
    )
    _apply_movements(cur, plan["inventory_movements"], primary_member["id"])

    # The committed counter is the sum of each active reservation's unshipped
    # balance; setting it after the ledger keeps `committed <= on_hand`.
    for item in plan["inventory_items"]:
        cur.execute(
            "update public.inventory_items set quantity_committed = %s where id = %s",
            (item["quantity_committed"], item["id"]),
        )

    _rebuild_ticket_history(cur)

    _insert(cur, "help_content", plan["help_content"])
    _insert(cur, "value_list_items", plan["value_list_items"])
    _insert(cur, "validation_settings", plan["validation_settings"])


def _print_summary(plan: dict) -> None:
    counts = {
        table: db.query(f"select count(*) as n from public.{table}")[0]["n"]
        for table in (
            "orders", "shipments", "customers", "trouble_tickets",
            "inventory_movements",
        )
    }
    print("")
    print(
        f"Demo data ready: {counts['orders']} orders, "
        f"{counts['shipments']} shipments, {counts['customers']} customers, "
        f"{counts['trouble_tickets']} tickets "
        "(including inventory-generated reports), "
        f"{counts['inventory_movements']} inventory movements."
    )
    print(f"Anchor date: {plan['meta']['today']} (seed {plan['meta']['seed']})")
    print("")
    print("Sign in at http://localhost:5173 with:")
    for credential in plan["meta"]["credentials"]:
        if credential["role"] == "admin" or credential["email"] == "member@dev.local":
            password = (
                ADMIN_PASSWORD if credential["password_key"] == demo_data.ADMIN_PASSWORD_KEY
                else MEMBER_PASSWORD
            )
            state = "" if credential["active"] else " (deactivated)"
            print(
                f"  {credential['email']:<48} / {password:<16} "
                f"{credential['role']:<6} {credential['org']}{state}"
            )
    print("")
    print("Open DEMO.md for the guided walkthrough and recovery steps.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-remote",
        action="store_true",
        help="allow resetting a database that is not on localhost/the compose db service",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=int(os.getenv("SEED_SEED", demo_data.DEFAULT_SEED)),
        help="deterministic RNG seed",
    )
    parser.add_argument(
        "--today",
        type=date.fromisoformat,
        default=None,
        help="anchor date for the generated history (default: today, UTC)",
    )
    args = parser.parse_args()

    url = _check_database_url(args.allow_remote)
    conn = _connect(url)
    try:
        _apply_schema(conn)
    finally:
        conn.close()

    print("Building the demo plan ...")
    plan = demo_data.build_plan(seed=args.seed, today=args.today)
    with db.transaction() as cur:
        _seed(cur, plan)
    _print_summary(plan)


if __name__ == "__main__":
    main()