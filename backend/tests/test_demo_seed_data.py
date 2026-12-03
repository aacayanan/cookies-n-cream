"""Offline checks for the deterministic demo dataset (db/demo_data.py).

The seed writer is exercised against a real Postgres by running the seed
itself; these tests keep the generated data honest without a database: volume,
date span, referential integrity, reservation/ledger math and the
multi-location pricing story.
"""

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from db import demo_data

TODAY = date(2026, 12, 3)
NOW = datetime(2026, 12, 3, 20, 0, tzinfo=timezone.utc)
START = date(2026, 6, 4)  # TODAY - HISTORY_DAYS


@pytest.fixture(scope="module")
def plan():
    return demo_data.build_plan(today=TODAY, now=NOW)


def test_plan_is_deterministic(plan):
    assert demo_data.build_plan(today=TODAY, now=NOW) == plan


def test_volume_and_history_span(plan):
    assert len(plan["organizations"]) == 3
    assert len(plan["customers"]) >= 60
    assert len(plan["inventory_items"]) == 24  # 6 flavours x 4 sizes
    assert len(plan["orders"]) >= 300
    assert len(plan["order_items"]) >= 700
    assert len(plan["shipments"]) >= 250
    assert len(plan["trouble_tickets"]) >= 60
    assert len(plan["inventory_movements"]) >= 800

    created = [order["created_at"] for order in plan["orders"]]
    assert min(created).date() >= START
    assert max(created) <= NOW
    assert (max(created).date() - min(created).date()).days >= 170


def test_customers_have_a_shipping_and_billing_address(plan):
    addresses = defaultdict(set)
    for row in plan["customer_addresses"]:
        addresses[row["customer_id"]].add(row["kind"])
    for customer in plan["customers"]:
        assert addresses[customer["id"]] == {"shipping", "billing"}
        assert customer["email"].endswith(".example")


def test_orders_reference_their_own_organization(plan):
    customers = {row["id"]: row for row in plan["customers"]}
    orgs = {row["id"] for row in plan["organizations"]}
    order_ids = set()
    for order in plan["orders"]:
        order_ids.add(order["id"])
        assert order["org_id"] in orgs
        assert customers[order["customer_id"]]["org_id"] == order["org_id"]
    for row in plan["order_items"]:
        assert row["order_id"] in order_ids


def test_shipment_tree_is_consistent(plan):
    orders = {row["id"]: row for row in plan["orders"]}
    shipments = {row["id"]: row for row in plan["shipments"]}
    boxes = {row["id"]: row for row in plan["shipment_boxes"]}
    order_item_ids = {row["id"] for row in plan["order_items"]}

    for shipment in plan["shipments"]:
        assert shipment["order_id"] in orders
        assert shipment["status"] in {
            "pending", "packed", "shipped", "in_transit", "delivered",
            "delayed", "cancelled",
        }
        if shipment["shipped_at"] is not None:
            assert shipment["shipped_at"] <= NOW
        if shipment["delivered_at"] is not None:
            assert shipment["delivered_at"] >= shipment["shipped_at"]
            assert shipment["delivered_at"] <= NOW
        if shipment["reshipment_of_shipment_id"] is not None:
            assert shipment["reshipment_of_shipment_id"] in shipments

    for box in plan["shipment_boxes"]:
        assert box["shipment_id"] in shipments

    pairs = set()
    for item in plan["shipment_box_items"]:
        assert item["shipment_box_id"] in boxes
        assert item["order_item_id"] in order_item_ids
        pair = (item["shipment_box_id"], item["order_item_id"])
        assert pair not in pairs, "one row per box and order line"
        pairs.add(pair)

    tracking = Counter(
        (row["org_id"], row["tracking_number"]) for row in plan["shipments"]
    )
    assert all(count == 1 for count in tracking.values())


def test_inventory_ledger_matches_the_final_counters(plan):
    by_item = defaultdict(list)
    for movement in plan["inventory_movements"]:
        by_item[movement["inventory_item_id"]].append(movement)

    final = {}
    for item in plan["inventory_items"]:
        movements = sorted(
            by_item[item["id"]],
            key=lambda row: (row["occurred_at"], row["key"]),
        )
        balance = 0
        for movement in movements:
            if movement["movement_type"] == "receipt":
                assert movement["quantity_delta"] > 0
                assert movement["disposition"] is None
            elif movement["movement_type"] == "shipment":
                assert movement["quantity_delta"] < 0
                assert movement["disposition"] == "shipped"
                assert movement["order_id"] is not None
            else:
                assert movement["quantity_delta"] != 0
                assert movement["disposition"] in (None, "defective", "spoilage")
            balance += movement["quantity_delta"]
            assert balance >= 0, f"{item['sku']} went negative at {movement['key']}"
        final[item["id"]] = balance
        assert balance == item["expected_on_hand"]
        assert item["quantity_committed"] <= balance

    # At least one item is out of stock and a handful sit at reorder level, so
    # the dashboard's low-stock alert and the shortage flow have real targets.
    low = [
        item for item in plan["inventory_items"]
        if final[item["id"]] - item["quantity_committed"] <= item["reorder_level"]
    ]
    assert len(low) >= 4
    assert any(
        final[item["id"]] - item["quantity_committed"] == 0 for item in low
    )


def test_reservations_drive_the_committed_counter(plan):
    committed = defaultdict(int)
    for reservation in plan["inventory_reservations"]:
        if reservation["status"] == "active":
            assert reservation["released_at"] is None
            assert 0 <= reservation["consumed_quantity"] < reservation["quantity"]
            committed[reservation["inventory_item_id"]] += (
                reservation["quantity"] - reservation["consumed_quantity"]
            )
        elif reservation["status"] == "released":
            assert reservation["released_at"] is not None
        else:
            assert reservation["status"] == "consumed"
            assert reservation["released_at"] is None
            assert reservation["consumed_quantity"] == reservation["quantity"]

    for item in plan["inventory_items"]:
        assert item["quantity_committed"] == committed[item["id"]]


def test_order_totals_and_customer_limits(plan):
    lines = defaultdict(list)
    for row in plan["order_items"]:
        lines[row["order_id"]].append(row)
    customers = {row["id"]: row for row in plan["customers"]}

    for order in plan["orders"]:
        subtotal = sum(
            (row["unit_price"] * row["quantity"] for row in lines[order["id"]]),
            Decimal("0.00"),
        )
        assert order["subtotal_amount"] == subtotal
        if order["status"] == "cancelled":
            assert order["total_amount"] in (Decimal("0.00"), order["shipping_cost"])
        else:
            assert order["total_amount"] == subtotal + order["shipping_cost"]

        status = customers[order["customer_id"]]["status"]
        if status == "shaky":
            assert subtotal <= Decimal("500.00")
        elif status == "ok":
            assert subtotal <= Decimal("3000.00")


def test_payments_never_exceed_the_order_total(plan):
    paid = defaultdict(Decimal)
    for payment in plan["order_payments"]:
        assert payment["amount"] >= 0
        assert payment["received_on"] <= TODAY
        paid[payment["order_id"]] += payment["amount"]
    for order in plan["orders"]:
        assert paid[order["id"]] <= order["total_amount"]


def test_tickets_have_coherent_lifecycles(plan):
    sources = Counter(row["source_module"] for row in plan["trouble_tickets"])
    assert sources["manual"] >= 30
    assert sources["inventory"] == 0  # inventory tickets are opened by the DB trigger
    assert sources["order_entry"] >= 2
    assert sources["shipment_tracking"] == 3

    for ticket in plan["trouble_tickets"]:
        assert ticket["status"] in {"open", "in_progress", "closed"}
        assert ticket["created_at"] <= NOW
        if ticket["status"] == "closed":
            assert ticket["resolved_at"] is not None
            assert ticket["resolved_at"] >= ticket["created_at"]
            assert ticket["resolved_at"] <= NOW
        else:
            assert ticket["resolved_at"] is None
        if ticket["reporter_kind"] == "customer":
            assert ticket["reporter_name"]


def test_multi_location_pricing_is_visible(plan):
    """The same destination and shipping type cost different amounts per branch."""
    regions = {row["name"]: row["id"] for row in plan["regions"]}
    orgs = {row["name"]: row["id"] for row in plan["organizations"]}
    pnw = regions["Pacific Northwest"]

    rates = defaultdict(list)
    for row in plan["shipping_rates"]:
        if row["region_id"] == pnw:
            rates[row["org_id"]].append(row)

    assert set(rates) == set(orgs.values())
    current_by_org = {
        org_id: max(row["rate"] for row in rows)
        for org_id, rows in rates.items()
    }
    assert len(set(current_by_org.values())) == 3, "rates must differ per branch"
    # Each pairing carries a rate history, not just the current price.
    assert all(len(rows) >= 8 for rows in rates.values())