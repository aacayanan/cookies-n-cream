"""Seed a dev organization, its admin account and the shipping catalogue.

Open signup is retired (DEC-003), so until invitations flow from a real
admin, this script is the only way to get an account. Idempotent: re-running
updates the org name and skips the admin if the email already exists.

It also seeds the shipping catalogue (C4): the global region list, one
shipping method per region, one vendor per region with a rating, and one
rate per method/vendor/region. Without those the shipping-options screen has
nothing to offer.

Env overrides: SEED_ORG_NAME, SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD.
Run inside the compose backend: docker compose exec backend python db/seed_dev.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

import auth_store  # noqa: E402
import db  # noqa: E402

ORG_NAME = os.getenv("SEED_ORG_NAME", "Cookies-n-Cream Dev")
ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@dev.local")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "dev-admin-123")

# The sample shipping catalogue. Each region gets one method, one vendor and
# one rate, so the regional shipping options have something to show.
REGIONS = [
    ("Pacific Northwest", "WA / OR / Northern CA"),
    ("Southwest", "AZ / NV / Southern CA"),
    ("Midwest", "IL / IN / OH / MI"),
    ("Northeast", "MA / NY / PA / NJ"),
]
SHIPPING_TYPE = "frozen"


def _seed_shipping_catalogue(cur, org_id, user_id) -> None:
    """The global region list and the org's methods, vendors and rates."""
    for order, (name, description) in enumerate(REGIONS):
        cur.execute(
            """
            insert into regions (name, description, sort_order)
            values (%s, %s, %s)
            on conflict (name) do update
            set description = excluded.description,
                sort_order = excluded.sort_order
            returning id
            """,
            (name, description, order),
        )
        region_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into shipping_methods
                (org_id, region_id, name, shipping_type, description)
            values (%s, %s, %s, %s, %s)
            on conflict (org_id, name) do update
            set region_id = excluded.region_id,
                shipping_type = excluded.shipping_type,
                description = excluded.description
            returning id
            """,
            (
                org_id,
                region_id,
                f"Frozen LTL - {name}",
                SHIPPING_TYPE,
                f"Palletized frozen freight for {name}",
            ),
        )
        method_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into shipping_vendors
                (org_id, region_id, name, shipping_type, rating)
            values (%s, %s, %s, %s, %s::public.vendor_rating)
            on conflict (org_id, name) do update
            set region_id = excluded.region_id,
                shipping_type = excluded.shipping_type,
                rating = excluded.rating
            returning id
            """,
            (
                org_id,
                region_id,
                f"Polar Parcel - {name}",
                SHIPPING_TYPE,
                "preferred" if order == 0 else "ok",
            ),
        )
        vendor_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into shipping_rates
                (org_id, shipping_vendor_id, shipping_method_id, region_id,
                 rate, effective_from)
            values (%s, %s, %s, %s, %s, current_date)
            on conflict (org_id, shipping_vendor_id, shipping_method_id,
                         region_id, effective_from)
            do update set rate = excluded.rate, is_active = true
            """,
            (org_id, vendor_id, method_id, region_id, 42.50 + order * 7.5),
        )


# C3: the order form needs inventory items (flavor + container size) and a
# customer with a shipping address. Seeded so the Orders UI is exercisable on a
# fresh dev database; idempotent like the rest of this script.
FLAVORS = ("Vanilla", "Chocolate")
CONTAINER_SIZES = ("Pint", "Quart")
INVENTORY_ITEMS = (
    ("ICE-VAN-QT", "Vanilla Quart Case", "Vanilla", "Quart", 100, 48.00),
    ("ICE-CHO-QT", "Chocolate Quart Case", "Chocolate", "Quart", 60, 52.00),
    ("ICE-VAN-PT", "Vanilla Pint Case", "Vanilla", "Pint", 80, 26.00),
)
DEMO_CUSTOMER = "Harbor Creamery"


def _seed_order_reference_data(cur, org_id, user_id) -> None:
    """Flavors, container sizes, inventory items, a planned receipt and a
    customer with a shipping address."""
    flavor_ids = {}
    for name in FLAVORS:
        cur.execute(
            """
            insert into product_flavors (name)
            values (%s)
            on conflict (name) do update set name = excluded.name
            returning id
            """,
            (name,),
        )
        flavor_ids[name] = cur.fetchone()["id"]

    size_ids = {}
    for name in CONTAINER_SIZES:
        cur.execute(
            """
            insert into container_sizes (name)
            values (%s)
            on conflict (name) do update set name = excluded.name
            returning id
            """,
            (name,),
        )
        size_ids[name] = cur.fetchone()["id"]

    for sku, name, flavor, size, on_hand, price in INVENTORY_ITEMS:
        cur.execute(
            """
            insert into inventory_items
                (sku, name, quantity_on_hand, unit_price, flavor_id,
                 container_size_id, created_by)
            values (%s, %s, %s, %s, %s, %s, %s)
            on conflict (sku) do update
            set name = excluded.name,
                unit_price = excluded.unit_price,
                flavor_id = excluded.flavor_id,
                container_size_id = excluded.container_size_id
            """,
            (sku, name, on_hand, price, flavor_ids[flavor], size_ids[size], user_id),
        )

    # A planned receipt gives the shortage screen an expected date (ORD-009).
    cur.execute("select id from inventory_items where sku = %s", ("ICE-CHO-QT",))
    chocolate_id = cur.fetchone()["id"]
    cur.execute(
        """
        select 1 from planned_receipts
        where inventory_item_id = %s and status = 'planned'
        """,
        (chocolate_id,),
    )
    if cur.fetchone() is None:
        cur.execute(
            """
            insert into planned_receipts
                (inventory_item_id, expected_date, expected_quantity, created_by)
            values (%s, current_date + 7, 40, %s)
            """,
            (chocolate_id, user_id),
        )

    cur.execute(
        "select id from customers where org_id = %s and name = %s",
        (org_id, DEMO_CUSTOMER),
    )
    if cur.fetchone() is not None:
        return

    cur.execute("select id from regions order by sort_order limit 1")
    region = cur.fetchone()
    cur.execute(
        """
        insert into customers (org_id, name, email, phone, status, created_by)
        values (%s, %s, %s, %s, 'ok', %s)
        returning id
        """,
        (org_id, DEMO_CUSTOMER, "orders@harbor.example", "555-0100", user_id),
    )
    customer_id = cur.fetchone()["id"]
    for kind in ("shipping", "billing"):
        cur.execute(
            """
            insert into customer_addresses
                (customer_id, kind, address_line_1, city, state, postal_code,
                 region_id, created_by)
            values (%s, %s::public.customer_address_kind, %s, %s, %s, %s, %s, %s)
            """,
            (
                customer_id,
                kind,
                "1200 Harbor Blvd",
                "Seattle",
                "WA",
                "98104",
                region["id"] if region else None,
                user_id,
            ),
        )


def main() -> None:
    password_hash = auth_store.hash_password(ADMIN_PASSWORD)
    with db.transaction() as cur:
        cur.execute(
            """
            insert into organizations (name)
            values (%s)
            on conflict (name) do update set name = excluded.name
            returning id
            """,
            (ORG_NAME,),
        )
        org_id = cur.fetchone()["id"]

        cur.execute(
            "select id from users where lower(email) = lower(%s)",
            (ADMIN_EMAIL,),
        )
        existing = cur.fetchone()
        if existing is not None:
            user_id = existing["id"]
            print(f"Admin {ADMIN_EMAIL!r} already exists - skipped.")
        else:
            cur.execute(
                """
                insert into users (email, password_hash)
                values (%s, %s)
                returning id
                """,
                (ADMIN_EMAIL, password_hash),
            )
            user_id = cur.fetchone()["id"]

            cur.execute(
                """
                insert into profiles (id, org_id, full_name, role)
                values (%s, %s, %s, 'admin')
                """,
                (user_id, org_id, "Dev Admin"),
            )

        _seed_shipping_catalogue(cur, org_id, user_id)
        _seed_order_reference_data(cur, org_id, user_id)

    print(f"Organization: {ORG_NAME!r} ({org_id})")
    print(f"Admin account: {ADMIN_EMAIL} (password from SEED_ADMIN_PASSWORD)")
    print(f"Shipping catalogue seeded: {len(REGIONS)} regions.")
    print(
        f"Order reference data seeded: {len(INVENTORY_ITEMS)} inventory items "
        f"and the {DEMO_CUSTOMER!r} customer."
    )


if __name__ == "__main__":
    main()
