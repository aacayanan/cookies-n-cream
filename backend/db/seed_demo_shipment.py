"""Seed demo shipment data (C4).

Order entry (C3) is not built yet, so there are no orders to ship. This
script creates the data a shipment needs so the shipment module can be
exercised end to end today: a customer with a shipping address in a region,
an order with two lines, and a shipment with a box, an activity history and
a lost-or-damaged record with its trouble ticket.

It is idempotent: re-running updates the same records rather than adding
another copy. Run it after ``seed_dev.py``:

    docker compose exec backend python db/seed_demo_shipment.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

import db  # noqa: E402

ORG_NAME = os.getenv("SEED_ORG_NAME", "Cookies-n-Cream Dev")
CUSTOMER_NAME = "Harbor Creamery"
REGION_NAME = "Pacific Northwest"
FLAVOR = "Vanilla"
SIZE = "1 gal tub"


def main() -> None:
    with db.transaction() as cur:
        cur.execute(
            "select id from organizations where name = %s", (ORG_NAME,)
        )
        org = cur.fetchone()
        if org is None:
            print(
                f"Organization {ORG_NAME!r} does not exist - run seed_dev.py first."
            )
            return
        org_id = org["id"]

        cur.execute("select id from users where email = %s", ("admin@dev.local",))
        admin = cur.fetchone()
        actor_id = admin["id"] if admin else None

        cur.execute("select id from regions where name = %s", (REGION_NAME,))
        region = cur.fetchone()
        if region is None:
            print(
                f"Region {REGION_NAME!r} does not exist - run seed_dev.py first."
            )
            return
        region_id = region["id"]

        # The catalogue entry this shipment ships by.
        cur.execute(
            """
            select m.id as method_id, v.id as vendor_id, r.rate
            from shipping_methods m
            join shipping_vendors v
              on v.shipping_type = m.shipping_type
             and v.region_id = m.region_id
            join shipping_rates r
              on r.shipping_method_id = m.id
             and r.shipping_vendor_id = v.id
             and r.region_id = m.region_id
            where m.org_id = %s and m.region_id = %s and m.is_active
              and v.is_active and r.is_active
              and r.effective_from <= current_date
            order by m.name
            limit 1
            """,
            (org_id, region_id),
        )
        option = cur.fetchone()
        if option is None:
            print(
                "No shipping option is maintained for this region - "
                "run seed_dev.py first."
            )
            return

        # The customer and its shipping address. customers has no unique
        # constraint on (org_id, name), so the row is looked up first.
        cur.execute(
            "select id from customers where org_id = %s and name = %s",
            (org_id, CUSTOMER_NAME),
        )
        existing_customer = cur.fetchone()
        if existing_customer is None:
            cur.execute(
                """
                insert into customers (org_id, name, email, status, created_by)
                values (%s, %s, 'orders@harbor.example', 'preferred', %s)
                returning id
                """,
                (org_id, CUSTOMER_NAME, actor_id),
            )
            customer_id = cur.fetchone()["id"]
        else:
            customer_id = existing_customer["id"]
            cur.execute(
                "update customers set status = 'preferred' where id = %s",
                (customer_id,),
            )

        cur.execute(
            """
            insert into customer_addresses
                (customer_id, kind, address_line_1, city, state, postal_code,
                 region_id, created_by)
            values (%s, 'shipping', '1200 Harbor Blvd', 'Seattle', 'WA',
                    '98104', %s, %s)
            on conflict (customer_id, kind) do update
            set address_line_1 = excluded.address_line_1,
                city = excluded.city,
                state = excluded.state,
                postal_code = excluded.postal_code,
                region_id = excluded.region_id
            returning id
            """,
            (customer_id, region_id, actor_id),
        )
        address_id = cur.fetchone()["id"]

        # The products and the stock the order ships.
        cur.execute(
            "insert into product_flavors (name) values (%s) "
            "on conflict (name) do update set name = excluded.name returning id",
            (FLAVOR,),
        )
        flavor_id = cur.fetchone()["id"]
        cur.execute(
            "insert into container_sizes (name) values (%s) "
            "on conflict (name) do update set name = excluded.name returning id",
            (SIZE,),
        )
        size_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into inventory_items
                (sku, name, flavor_id, container_size_id, quantity_on_hand,
                 unit_price, created_by)
            values ('DEMO-001', 'Vanilla 1 gal', %s, %s, 40, 25.00, %s)
            on conflict (sku) do update
            set flavor_id = excluded.flavor_id,
                container_size_id = excluded.container_size_id
            returning id
            """,
            (flavor_id, size_id, actor_id),
        )
        item_id = cur.fetchone()["id"]

        # The order, ready to ship. The demo order is found by its shipment's
        # tracking number, so re-running updates the same order rather than
        # adding another copy.
        cur.execute(
            """
            select o.id, o.order_number
            from orders o
            join shipments s on s.order_id = o.id
            where o.org_id = %s and o.customer_id = %s
              and s.tracking_number like 'DEMO-TRK-%%'
            order by o.order_number
            limit 1
            """,
            (org_id, customer_id),
        )
        existing_order = cur.fetchone()

        if existing_order is None:
            cur.execute(
                """
                insert into orders (org_id, customer_id, status, created_by)
                values (%s, %s, 'ready_to_ship', %s)
                returning id, order_number
                """,
                (org_id, customer_id, actor_id),
            )
            order = cur.fetchone()
        else:
            order = existing_order
            cur.execute(
                "update orders set status = 'ready_to_ship' where id = %s",
                (order["id"],),
            )
        order_id = order["id"]

        cur.execute(
            """
            insert into order_items
                (order_id, inventory_item_id, quantity, unit_price)
            values (%s, %s, 12, 25.00)
            on conflict (order_id, inventory_item_id) do update
            set quantity = excluded.quantity
            returning id
            """,
            (order_id, item_id),
        )
        order_item_id = cur.fetchone()["id"]

        # The shipment: one box carrying four of the twelve cases, so the
        # order is partially fulfilled.
        tracking_number = f"DEMO-TRK-{order['order_number']}"
        cur.execute(
            "select id from shipments where org_id = %s and tracking_number = %s",
            (org_id, tracking_number),
        )
        existing_shipment = cur.fetchone()
        if existing_shipment is None:
            cur.execute(
                """
                insert into shipments
                    (org_id, order_id, carrier, tracking_number, status,
                     shipped_at, estimated_delivery_date, destination_address_id,
                     destination_address_line_1, destination_city,
                     destination_state, destination_postal_code,
                     destination_region_id, shipping_cost, created_by)
                values (%s, %s, 'Polar Parcel', %s, 'in_transit',
                        now() - interval '1 day', current_date + 3, %s,
                        '1200 Harbor Blvd', 'Seattle',
                        'WA', '98104', %s, %s, %s)
                returning id
                """,
                (
                    org_id,
                    order_id,
                    tracking_number,
                    address_id,
                    region_id,
                    option["rate"],
                    actor_id,
                ),
            )
            shipment_id = cur.fetchone()["id"]
        else:
            shipment_id = existing_shipment["id"]
            cur.execute(
                """
                update shipments
                   set status = 'in_transit',
                       shipped_at = now() - interval '1 day',
                       estimated_delivery_date = current_date + 3,
                       destination_address_id = %s,
                       shipping_cost = %s
                 where id = %s
                """,
                (address_id, option["rate"], shipment_id),
            )

        cur.execute(
            """
            insert into shipment_boxes
                (shipment_id, box_number, shipping_method_id,
                 shipping_vendor_id, shipping_cost, created_by)
            values (%s, 1, %s, %s, %s, %s)
            on conflict (shipment_id, box_number) do update
            set shipping_method_id = excluded.shipping_method_id,
                shipping_vendor_id = excluded.shipping_vendor_id,
                shipping_cost = excluded.shipping_cost
            returning id
            """,
            (
                shipment_id,
                option["method_id"],
                option["vendor_id"],
                option["rate"],
                actor_id,
            ),
        )
        box_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into shipment_box_items
                (shipment_box_id, order_item_id, quantity)
            values (%s, %s, 4)
            on conflict (shipment_box_id, order_item_id) do update
            set quantity = excluded.quantity
            """,
            (box_id, order_item_id),
        )

        # The activity history. It is append-only, so it is only written the
        # first time the shipment is seeded.
        cur.execute(
            "select count(*) as n from shipment_events where shipment_id = %s",
            (shipment_id,),
        )
        if cur.fetchone()["n"] == 0:
            for status, notes in (
                ("packed", "Boxes sealed"),
                ("shipped", "Handed to Polar Parcel"),
                ("in_transit", "Departed the Seattle hub"),
            ):
                cur.execute(
                    """
                    insert into shipment_events
                        (shipment_id, status, notes, created_by)
                    values (%s, %s::public.shipment_status, %s, %s)
                    """,
                    (shipment_id, status, notes, actor_id),
                )

        # A damaged box with its trouble ticket, so the loss/damage path and
        # the ticket link are both visible.
        cur.execute(
            """
            select id, ticket_id from shipment_loss_damage
            where shipment_id = %s and description = 'Crushed pallet on arrival'
            """,
            (shipment_id,),
        )
        existing_loss = cur.fetchone()
        if existing_loss is None:
            cur.execute(
                """
                insert into shipment_loss_damage
                    (shipment_id, shipment_box_id, problem_type, description,
                     shipping_vendor_id, cost, reported_by)
                values (%s, %s, 'damaged', 'Crushed pallet on arrival', %s,
                        120.00, %s)
                returning id
                """,
                (shipment_id, box_id, option["vendor_id"], actor_id),
            )
            loss_id = cur.fetchone()["id"]
        else:
            loss_id = existing_loss["id"]

        if existing_loss is None or existing_loss["ticket_id"] is None:
            cur.execute(
                """
                insert into trouble_tickets
                    (org_id, order_id, shipment_id, title, description,
                     priority, status, created_by)
                values (%s, %s, %s, %s, %s, 'medium', 'open', %s)
                returning id
                """,
                (
                    org_id,
                    order_id,
                    shipment_id,
                    f"Damaged box on order {order['order_number']}",
                    "Crushed pallet on arrival (vendor: Polar Parcel)",
                    actor_id,
                ),
            )
            ticket_id = cur.fetchone()["id"]

            cur.execute(
                "update shipment_loss_damage set ticket_id = %s where id = %s",
                (ticket_id, loss_id),
            )
        else:
            ticket_id = existing_loss["ticket_id"]

    print(f"Demo shipment created for order {order['order_number']}.")
    print(f"  Customer: {CUSTOMER_NAME} ({REGION_NAME})")
    print(f"  Shipment: {shipment_id} with one box carrying 4 of 12 cases")
    print(f"  Trouble ticket: {ticket_id} for a damaged box")


if __name__ == "__main__":
    main()
