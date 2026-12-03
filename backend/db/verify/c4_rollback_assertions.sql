-- Rollback assertions for ticket C4 — Shipment tracking.
--
-- Run against a database that has had
-- backend/db/down/03_20261202_c4_shipments.down.sql applied. Each failure
-- raises an exception naming what did not come back, so a plain `psql -f` is
-- enough to check them.
--
--   bash backend/db/verify/verify_c4_schema.sh
--
begin;

do $$
declare
  v_missing text;
begin
  ---------------------------------------------------------------------
  -- The C4 objects are gone.
  ---------------------------------------------------------------------
  foreach v_missing in array array[
    'public.regions',
    'public.shipping_methods',
    'public.shipping_vendors',
    'public.shipping_rates',
    'public.shipment_boxes',
    'public.shipment_box_items',
    'public.shipment_loss_damage'
  ]
  loop
    if to_regclass(v_missing) is not null then
      raise exception 'ROLLBACK FAIL: % still exists after the C4 rollback', v_missing;
    end if;
  end loop;

  if exists (
    select 1 from pg_type where typname in ('vendor_rating', 'shipment_loss_damage_type')
  ) then
    raise exception 'ROLLBACK FAIL: a C4 enum type still exists after the rollback';
  end if;

  if to_regprocedure('public.guard_shipment_retention()') is not null then
    raise exception 'ROLLBACK FAIL: the retention function still exists after the rollback';
  end if;

  if exists (
    select 1
      from pg_trigger
     where tgrelid = 'public.shipments'::regclass
       and tgname = 'shipments_guard_retention'
  ) then
    raise exception 'ROLLBACK FAIL: the retention trigger still exists after the rollback';
  end if;

  ---------------------------------------------------------------------
  -- The C1 columns are gone from the altered tables.
  ---------------------------------------------------------------------
  if exists (
    select 1
      from information_schema.columns
     where table_schema = 'public'
       and table_name = 'customer_addresses'
       and column_name = 'region_id'
  ) then
    raise exception
      'ROLLBACK FAIL: customer_addresses.region_id still exists after the rollback';
  end if;

  if exists (
    select 1
      from information_schema.columns
     where table_schema = 'public'
       and table_name = 'shipments'
       and column_name in (
         'destination_address_id', 'destination_address_line_1',
         'destination_address_line_2', 'destination_city', 'destination_state',
         'destination_postal_code', 'destination_region_id', 'shipping_cost',
         'payment_received_at', 'reshipment_of_shipment_id'
       )
  ) then
    raise exception
      'ROLLBACK FAIL: a C4 column still exists on shipments after the rollback';
  end if;

  ---------------------------------------------------------------------
  -- The baseline's global tracking-number uniqueness is back, and the
  -- org-scoped one is gone.
  ---------------------------------------------------------------------
  if not exists (
    select 1
      from pg_constraint
     where conrelid = 'public.shipments'::regclass
       and conname = 'shipments_tracking_number_key'
  ) then
    raise exception
      'ROLLBACK FAIL: the global tracking-number constraint did not come back';
  end if;

  if exists (
    select 1
      from pg_constraint
     where conrelid = 'public.shipments'::regclass
       and conname = 'shipments_org_id_tracking_number_key'
  ) then
    raise exception
      'ROLLBACK FAIL: the org-scoped tracking-number constraint survived the rollback';
  end if;

  ---------------------------------------------------------------------
  -- The C1 objects are untouched.
  ---------------------------------------------------------------------
  if to_regclass('public.customer_addresses') is null then
    raise exception 'ROLLBACK FAIL: the C1 customer_addresses table was removed';
  end if;

  if to_regclass('public.inventory_movements') is null then
    raise exception 'ROLLBACK FAIL: the C1 inventory_movements table was removed';
  end if;

  if not exists (
    select 1
      from information_schema.columns
     where table_schema = 'public'
       and table_name = 'inventory_items'
       and column_name = 'quantity_committed'
  ) then
    raise exception
      'ROLLBACK FAIL: the C1 inventory_items.quantity_committed column was removed';
  end if;

  if not exists (
    select 1
      from information_schema.columns
     where table_schema = 'public'
       and table_name = 'customers'
       and column_name = 'status'
  ) then
    raise exception 'ROLLBACK FAIL: the C1 customers.status column was removed';
  end if;
end $$;

commit;
