"""Unit tests for order_logic.py (pure functions: no Flask, DB, or auth)."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

import order_logic as ol
from order_logic import OrderC4IntegrationError


# --- derive_line_fulfillment ---------------------------------------------------


def test_fulfillment_states_unshipped_partial_full():
    items = [
        {"id": "a", "quantity": 5},
        {"id": "b", "quantity": 5},
        {"id": "c", "quantity": 5},
    ]
    boxes = [
        {"order_item_id": "b", "quantity": 2},
        {"order_item_id": "c", "quantity": 3},
        {"order_item_id": "c", "quantity": 2},  # sums across boxes
    ]

    result = {r["order_item_id"]: r for r in ol.derive_line_fulfillment(items, boxes)}

    assert result["a"]["fulfillment_state"] == "unshipped"
    assert result["a"]["unshipped_quantity"] == 5
    assert result["b"]["fulfillment_state"] == "partial"
    assert result["b"]["unshipped_quantity"] == 3
    assert result["c"]["fulfillment_state"] == "full"
    assert result["c"]["shipped_quantity"] == 5
    assert result["c"]["unshipped_quantity"] == 0  # clamped, never negative


# --- sync_reservations_on_box_change -------------------------------------------


def _reservation_setup(committed=5, ordered=5):
    return (
        {"oi-1": {"quantity": ordered, "inventory_item_id": "inv-1"}},
        {"inv-1": {"quantity_committed": committed}},
    )


def test_partial_shipment_consumes_committed_stock():
    order_items, inventory = _reservation_setup()

    deltas = ol.sync_reservations_on_box_change(
        order_items_by_id=order_items,
        inventory_by_id=inventory,
        new_box_items=[{"order_item_id": "oi-1", "quantity": 2}],
    )

    assert deltas == {"inv-1": 2}
    assert inventory["inv-1"]["quantity_committed"] == 3


def test_reducing_box_quantity_restores_committed_stock():
    order_items, inventory = _reservation_setup(committed=2)

    deltas = ol.sync_reservations_on_box_change(
        order_items_by_id=order_items,
        inventory_by_id=inventory,
        prior_box_items=[{"order_item_id": "oi-1", "quantity": 3}],
        new_box_items=[{"order_item_id": "oi-1", "quantity": 1}],
    )

    assert deltas == {"inv-1": -2}
    assert inventory["inv-1"]["quantity_committed"] == 4


def test_unchanged_box_is_a_no_op():
    order_items, inventory = _reservation_setup()
    box = [{"order_item_id": "oi-1", "quantity": 2}]

    deltas = ol.sync_reservations_on_box_change(
        order_items_by_id=order_items,
        inventory_by_id=inventory,
        prior_box_items=box,
        new_box_items=box,
    )

    assert deltas == {}
    assert inventory["inv-1"]["quantity_committed"] == 5


def test_shipping_more_than_ordered_is_rejected_422():
    order_items, inventory = _reservation_setup(ordered=5)

    with pytest.raises(OrderC4IntegrationError) as exc:
        ol.sync_reservations_on_box_change(
            order_items_by_id=order_items,
            inventory_by_id=inventory,
            new_box_items=[{"order_item_id": "oi-1", "quantity": 6}],
        )

    assert exc.value.code == "INVALID_SHIPPED_QUANTITY"
    assert exc.value.status_code == 422


def test_unknown_order_item_is_rejected_422():
    order_items, inventory = _reservation_setup()

    with pytest.raises(OrderC4IntegrationError) as exc:
        ol.sync_reservations_on_box_change(
            order_items_by_id=order_items,
            inventory_by_id=inventory,
            new_box_items=[{"order_item_id": "nope", "quantity": 1}],
        )

    assert exc.value.code == "INVALID_ORDER_ITEM"
    assert exc.value.status_code == 422


def test_insufficient_committed_stock_is_rejected_409():
    order_items, inventory = _reservation_setup(committed=1)

    with pytest.raises(OrderC4IntegrationError) as exc:
        ol.sync_reservations_on_box_change(
            order_items_by_id=order_items,
            inventory_by_id=inventory,
            new_box_items=[{"order_item_id": "oi-1", "quantity": 3}],
        )

    assert exc.value.code == "INSUFFICIENT_COMMITTED_STOCK"
    assert exc.value.status_code == 409
    assert inventory["inv-1"]["quantity_committed"] == 1  # untouched


# --- sum_incurred_shipping -----------------------------------------------------


def test_sum_uses_shipment_cost_and_falls_back_to_box_costs():
    shipments = [
        {"shipping_cost": "40.00"},
        {"boxes": [{"shipping_cost": "5.10"}, {"shipping_cost": "4.90"}]},
    ]

    assert ol.sum_incurred_shipping(shipments) == Decimal("50.00")


def test_sum_of_no_shipments_is_zero():
    assert ol.sum_incurred_shipping([]) == Decimal("0.00")


def test_money_rounds_half_up():
    assert ol.sum_incurred_shipping([{"shipping_cost": "1.005"}]) == Decimal("1.01")


# --- apply_ord_014_post_shipment_billing ---------------------------------------


def test_cancel_after_shipment_bills_incurred_shipping_only():
    order = {"status": "shipped", "billed_shipping_amount": "0.00"}
    shipments = [{"status": "shipped", "shipping_cost": "40.00"}]

    result = ol.apply_ord_014_post_shipment_billing(
        order,
        shipments,
        action="cancel",
        # client-supplied values must be ignored
        ignore_client_payload={"shipping_cost": "0.00", "total_amount": "0.01"},
    )

    assert result["status"] == "cancelled"
    assert result["billed_shipping_amount"] == "40.00"
    assert result["shipping_adjustment_amount"] == "40.00"
    assert result["total_amount"] == "40.00"


def test_modify_after_shipment_adds_incurred_shipping_to_subtotal():
    order = {
        "status": "partially_shipped",
        "subtotal_amount": "200.00",
        "billed_shipping_amount": "15.00",
    }
    shipments = [{"status": "in_transit", "shipping_cost": "40.00"}]

    result = ol.apply_ord_014_post_shipment_billing(order, shipments, action="modify")

    assert result["total_amount"] == "240.00"
    assert result["shipping_adjustment_amount"] == "25.00"  # charge due


def test_overbilled_shipping_produces_negative_adjustment_refund():
    order = {"status": "shipped", "subtotal_amount": "100.00", "billed_shipping_amount": "50.00"}
    shipments = [{"status": "delivered", "shipping_cost": "40.00"}]

    result = ol.apply_ord_014_post_shipment_billing(order, shipments, action="modify")

    assert result["shipping_adjustment_amount"] == "-10.00"


def test_cancel_before_shipment_zeroes_everything():
    order = {"status": "reserved", "billed_shipping_amount": "0.00"}

    result = ol.apply_ord_014_post_shipment_billing(order, [], action="cancel")

    assert result["status"] == "cancelled"
    assert result["total_amount"] == "0.00"
    assert result["shipping_cost"] == "0.00"
    assert result["incurred_shipping_cost"] == "0.00"


def test_unsupported_action_after_shipment_raises_400():
    order = {"status": "shipped"}

    with pytest.raises(OrderC4IntegrationError) as exc:
        ol.apply_ord_014_post_shipment_billing(
            order, [{"status": "shipped", "shipping_cost": "1.00"}], action="refund"
        )

    assert exc.value.code == "INVALID_ACTION"
    assert exc.value.status_code == 400


# --- sync_payment_date_to_shipments (ORD-015) ----------------------------------


def test_payment_date_string_syncs_to_all_shipments_at_utc_midnight():
    order = {}
    shipments = [{"id": "s1"}, {"id": "s2"}]

    ol.sync_payment_date_to_shipments(order, shipments, "2026-12-02")

    assert order["payment_date"] == "2026-12-02"
    for s in shipments:
        assert s["payment_received_at"] == "2026-12-02T00:00:00+00:00"


def test_naive_datetime_is_treated_as_utc():
    order = {}
    shipments = [{}]

    ol.sync_payment_date_to_shipments(order, shipments, datetime(2026, 12, 2, 9, 30))

    assert shipments[0]["payment_received_at"] == "2026-12-02T09:30:00+00:00"
    assert order["payment_date"] == "2026-12-02"


def test_aware_iso_string_is_preserved():
    order = {}
    shipments = [{}]

    ol.sync_payment_date_to_shipments(order, shipments, "2026-12-02T10:00:00+00:00")

    assert shipments[0]["payment_received_at"] == "2026-12-02T10:00:00+00:00"


# --- teardown_order_respecting_retention ---------------------------------------


def test_teardown_success():
    deleted = []

    result = ol.teardown_order_respecting_retention(deleted.append, "o-1")

    assert result == {"ok": True, "order_id": "o-1", "deleted": True}
    assert deleted == ["o-1"]


class _PgError(Exception):
    def __init__(self, pgcode):
        super().__init__("boom")
        self.pgcode = pgcode


def _raiser(exc):
    def _fn(_order_id):
        raise exc

    return _fn


def test_teardown_maps_ice01_pgcode_to_409():
    with pytest.raises(OrderC4IntegrationError) as exc:
        ol.teardown_order_respecting_retention(_raiser(_PgError("ICE01")), "o-1")

    assert exc.value.code == "SHIPMENT_RETENTION_HOLD"
    assert exc.value.status_code == 409


def test_teardown_maps_ice01_in_message_to_409():
    with pytest.raises(OrderC4IntegrationError):
        ol.teardown_order_respecting_retention(
            _raiser(RuntimeError("error ICE01: retained")), "o-1"
        )


def test_teardown_reraises_other_errors():
    with pytest.raises(RuntimeError, match="disk full"):
        ol.teardown_order_respecting_retention(_raiser(RuntimeError("disk full")), "o-1")


# --- build_orders_response_for_shipments ---------------------------------------


def test_orders_response_shape_and_shipping_totals():
    orders = [{"id": "o-1", "customer_id": "c-1", "status": "shipped", "subtotal_amount": "200.00"}]
    customers = {"c-1": {"id": "c-1", "name": "Creamery", "number": "C-100", "status": "ok"}}
    items = {"o-1": [{"id": "oi-1", "inventory_item_id": "inv-1", "quantity": 2, "unit_price": "100"}]}
    inventory = {"inv-1": {"id": "inv-1", "name": "Quart Case"}}
    shipments = {
        "o-1": [
            {
                "id": "s-1",
                "status": "shipped",
                "shipping_cost": "40.00",
                "destination_name": "Creamery",
                "destination_city": "San Diego",
            }
        ]
    }

    [out] = ol.build_orders_response_for_shipments(orders, customers, items, inventory, shipments)

    assert out["shipping_cost"] == "40.00"
    assert out["total_amount"] == "240.00"
    assert out["customer"]["name"] == "Creamery"
    assert out["order_items"] == [
        {"id": "oi-1", "quantity": 2, "unit_price": "100.00", "inventory": {"id": "inv-1", "name": "Quart Case"}}
    ]
    assert out["shipment_destinations"][0]["destination_city"] == "San Diego"


def test_orders_response_without_shipments_uses_stored_shipping_cost():
    orders = [{"id": "o-1", "customer_id": "c-1", "subtotal_amount": "100.00", "shipping_cost": "7.50"}]

    [out] = ol.build_orders_response_for_shipments(orders, {}, {}, {})

    assert out["shipping_cost"] == "7.50"
    assert out["total_amount"] == "107.50"
    assert out["status"] == "reserved"  # default