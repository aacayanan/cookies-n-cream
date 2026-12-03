-- Rollback for C3 — Order entry: dates, totals, payments and reservations.
-- Reverses backend/db/init/04_20261202_c3_orders.sql and restores the C4 shape.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/04_20261202_c3_orders.down.sql
--
-- Everything below runs in one transaction and is idempotent (if exists
-- throughout).
begin;

-- ===========================================================================
-- 1. Payments and reservations first — they point at orders/order_items.
-- ===========================================================================

drop table if exists public.order_payments;
drop table if exists public.inventory_reservations;

drop type if exists public.reservation_status;

-- ===========================================================================
-- 2. orders back to its C4 shape.
-- ===========================================================================

drop index if exists public.orders_payment_received_at_idx;

alter table public.orders
  drop column if exists payment_received_at,
  drop column if exists total_amount,
  drop column if exists shipping_adjustment_amount,
  drop column if exists billed_shipping_amount,
  drop column if exists shipping_cost,
  drop column if exists subtotal_amount,
  drop column if exists expected_ship_date,
  drop column if exists requested_receipt_date,
  drop column if exists requested_shipping_type;

commit;
