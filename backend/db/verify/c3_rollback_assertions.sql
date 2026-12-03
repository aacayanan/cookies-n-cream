-- Rollback assertions for ticket C3 — Order entry.
--
-- Run against a database that has had
-- backend/db/down/04_20261202_c3_orders.down.sql applied. Each failure raises
-- an exception naming what did not come back.
--
--   bash backend/db/verify/verify_c3_schema.sh
begin;

do $$
declare
  v_missing text;
begin
  ---------------------------------------------------------------------
  -- The C3 tables and enum are gone.
  ---------------------------------------------------------------------
  foreach v_missing in array array[
    'public.inventory_reservations',
    'public.order_payments'
  ]
  loop
    if to_regclass(v_missing) is not null then
      raise exception 'ROLLBACK FAIL: % still exists after the C3 rollback', v_missing;
    end if;
  end loop;

  if exists (select 1 from pg_type where typname = 'reservation_status') then
    raise exception 'ROLLBACK FAIL: reservation_status still exists after the rollback';
  end if;

  ---------------------------------------------------------------------
  -- The C3 order columns are gone.
  ---------------------------------------------------------------------
  if exists (
    select 1 from information_schema.columns
     where table_schema = 'public' and table_name = 'orders'
       and column_name in (
         'requested_shipping_type', 'requested_receipt_date',
         'expected_ship_date', 'subtotal_amount', 'shipping_cost',
         'billed_shipping_amount', 'shipping_adjustment_amount',
         'total_amount', 'payment_received_at'
       )
  ) then
    raise exception 'ROLLBACK FAIL: a C3 orders column still exists after the rollback';
  end if;

  ---------------------------------------------------------------------
  -- The C4 shape survives: the shipment retention objects are untouched.
  ---------------------------------------------------------------------
  if to_regprocedure('public.guard_shipment_retention()') is null then
    raise exception 'ROLLBACK FAIL: the C4 retention function was lost';
  end if;

  if to_regclass('public.shipments') is null
     or to_regclass('public.shipment_box_items') is null then
    raise exception 'ROLLBACK FAIL: the C4 shipment tables were lost';
  end if;
end;
$$;

commit;
