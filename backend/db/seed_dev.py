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
#
# The flavor catalogue also drives the inventory cards. image_key names a file
# under frontend/src/assets/inventory-pictures/; Vite resolves it at build time,
# so the database — not the React code — decides which photo a flavor uses.
FLAVORS = (
    (
        "Classic Vanilla",
        "Smooth, creamy, and versatile. A dependable core flavor suitable for "
        "customers of all ages and an ideal base for toppings or mix-ins.",
        "classic-vanilla.jpg",
        0,
    ),
    (
        "Rich Chocolate",
        "A rich, indulgent chocolate flavor with a deep cocoa profile and a "
        "smooth, dense texture. A strong choice for customers seeking a "
        "traditional premium dessert.",
        "rich-chocolate.png",
        1,
    ),
    (
        "Strawberry Cream",
        "A bright, refreshing strawberry flavor with a soft pink appearance "
        "and a sweet fruit-forward finish. Works well as a seasonal or "
        "family-friendly offering.",
        "strawberry-cream.jpg",
        2,
    ),
    (
        "Mint Chocolate Chip",
        "Cool mint ice cream combined with rich chocolate chips for a "
        "refreshing flavor with contrasting textures. Its green color also "
        "adds visual variety to a product catalog.",
        "mint-chocolate-chip.webp",
        3,
    ),
    (
        "Cookies & Cream",
        "Creamy vanilla ice cream packed with dark chocolate cookie pieces. "
        "It offers a familiar flavor profile with a visually distinctive "
        "mix-in texture.",
        "cookies-n-cream.png",
        4,
    ),
    (
        "Salted Caramel",
        "Buttery caramel flavor balanced by a light touch of salt. It has a "
        "premium, indulgent positioning that would work well as a "
        "higher-margin specialty item.",
        "salted-caramel.jpg",
        5,
    ),
)

# Earlier dev databases seeded the short names. Rename in place so inventory
# items keep pointing at the same flavor row instead of orphaning it.
LEGACY_FLAVOR_NAMES = (
    ("Vanilla", "Classic Vanilla"),
    ("Chocolate", "Rich Chocolate"),
)

# Container sizes are the global reference list; sort_order drives the order
# the per-SKU rows appear in on each flavor card. Every flavor is stocked in
# all four sizes so the cards show a real size mix, not just quarts.
CONTAINER_SIZES = (
    ("Pint", 0),
    ("Quart", 1),
    ("Half Gallon", 2),
    ("Gallon", 3),
)

# Dev-only SKU codes, opening stock and pricing. The flavor premium keeps the
# quart prices the catalogue had before while the other sizes scale from it.
FLAVOR_SKU_CODES = {
    "Classic Vanilla": "VAN",
    "Rich Chocolate": "CHO",
    "Strawberry Cream": "STR",
    "Mint Chocolate Chip": "MNT",
    "Cookies & Cream": "CNC",
    "Salted Caramel": "SLT",
}
SIZE_SKU_CODES = {"Pint": "PT", "Quart": "QT", "Half Gallon": "HG", "Gallon": "GL"}
SIZE_OPENING_STOCK = {"Pint": 80, "Quart": 60, "Half Gallon": 40, "Gallon": 25}
SIZE_BASE_PRICE = {
    "Pint": 26.00,
    "Quart": 48.00,
    "Half Gallon": 78.00,
    "Gallon": 128.00,
}
FLAVOR_PREMIUM = {
    "Classic Vanilla": 0.00,
    "Rich Chocolate": 4.00,
    "Strawberry Cream": 2.00,
    "Mint Chocolate Chip": 6.00,
    "Cookies & Cream": 8.00,
    "Salted Caramel": 10.00,
}
INVENTORY_ITEMS = tuple(
    # sku, name, flavor, container size, on hand, unit price
    (
        f"ICE-{FLAVOR_SKU_CODES[name]}-{SIZE_SKU_CODES[size]}",
        f"{name} {size} Case",
        name,
        size,
        SIZE_OPENING_STOCK[size],
        SIZE_BASE_PRICE[size] + FLAVOR_PREMIUM[name],
    )
    for name, _description, _image_key, _sort_order in FLAVORS
    for size, _size_order in CONTAINER_SIZES
)

# Pre-existing demo stock that is not part of the catalogue. It has order and
# movement history, so it is retired (INV-006) rather than hard-deleted.
LEGACY_INVENTORY_SKUS = ("DEMO-001",)

DEMO_CUSTOMER = "Harbor Creamery"


def _seed_order_reference_data(cur, org_id, user_id) -> None:
    """Flavors, container sizes, inventory items, a planned receipt and a
    customer with a shipping address."""
    for old_name, new_name in LEGACY_FLAVOR_NAMES:
        cur.execute(
            """
            update product_flavors f
            set name = %s
            where f.name = %s
              and not exists (
                select 1 from product_flavors other where other.name = %s
              )
            """,
            (new_name, old_name, new_name),
        )

    flavor_ids = {}
    for name, description, image_key, sort_order in FLAVORS:
        cur.execute(
            """
            insert into product_flavors (name, description, image_key, sort_order)
            values (%s, %s, %s, %s)
            on conflict (name) do update
            set description = excluded.description,
                image_key = excluded.image_key,
                sort_order = excluded.sort_order,
                is_active = true
            returning id
            """,
            (name, description, image_key, sort_order),
        )
        flavor_ids[name] = cur.fetchone()["id"]

    # If a partial earlier seed left both the short and full names in place,
    # move any stock onto the full row and retire the short one.
    for old_name, new_name in LEGACY_FLAVOR_NAMES:
        cur.execute(
            """
            update inventory_items i
            set flavor_id = new.id
            from product_flavors old, product_flavors new
            where i.flavor_id = old.id
              and old.id <> new.id
              and old.name = %s
              and new.name = %s
            """,
            (old_name, new_name),
        )
        cur.execute(
            """
            update product_flavors old
            set is_active = false
            where old.name = %s
              and exists (
                select 1 from product_flavors new where new.name = %s
              )
            """,
            (old_name, new_name),
        )

    size_ids = {}
    for name, sort_order in CONTAINER_SIZES:
        cur.execute(
            """
            insert into container_sizes (name, sort_order)
            values (%s, %s)
            on conflict (name) do update set sort_order = excluded.sort_order
            returning id
            """,
            (name, sort_order),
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

    # Retire the hand-made demo SKUs. Their order lines and movement history
    # still reference the row, so the only safe catalogue removal is inactive.
    for sku in LEGACY_INVENTORY_SKUS:
        cur.execute(
            """
            update inventory_items
            set is_active = false,
                deactivated_at = coalesce(deactivated_at, now()),
                deactivated_by = coalesce(deactivated_by, %s)
            where sku = %s and is_active
            """,
            (user_id, sku),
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
