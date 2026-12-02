-- Assertions for the C1 rollback
-- (docs/audit/issues/C1-schema-foundations.md, acceptance criterion 6).
--
-- Run after backend/db/down/02_20261202_c1_schema_expansion.down.sql has been
-- applied. Checks that the baseline shape of backend/db/init/01_schema.sql is
-- restored and that nothing from the C1 expansion is left behind.
--
begin;

do $$
declare
  restored text;
  removed text;
begin
  ---------------------------------------------------------------------
  -- Tables introduced by C1 are gone.
  ---------------------------------------------------------------------
  if to_regclass('public.customer_addresses') is not null then
    raise exception 'AC6 FAIL: customer_addresses still exists';
  end if;

  if to_regclass('public.product_flavors') is not null then
    raise exception 'AC6 FAIL: product_flavors still exists';
  end if;

  if to_regclass('public.container_sizes') is not null then
    raise exception 'AC6 FAIL: container_sizes still exists';
  end if;

  if to_regclass('public.planned_receipts') is not null then
    raise exception 'AC6 FAIL: planned_receipts still exists';
  end if;

  if to_regclass('public.inventory_movements') is not null then
    raise exception 'AC6 FAIL: inventory_movements still exists';
  end if;

  ---------------------------------------------------------------------
  -- Enums introduced by C1 are gone.
  ---------------------------------------------------------------------
  if to_regtype('public.customer_status') is not null then
    raise exception 'AC6 FAIL: the customer_status type still exists';
  end if;

  if to_regtype('public.customer_address_kind') is not null then
    raise exception 'AC6 FAIL: the customer_address_kind type still exists';
  end if;

  if to_regtype('public.inventory_movement_type') is not null then
    raise exception 'AC6 FAIL: the inventory_movement_type type still exists';
  end if;

  if to_regtype('public.inventory_disposition') is not null then
    raise exception 'AC6 FAIL: the inventory_disposition type still exists';
  end if;

  if to_regtype('public.planned_receipt_status') is not null then
    raise exception 'AC6 FAIL: the planned_receipt_status type still exists';
  end if;

  ---------------------------------------------------------------------
  -- Functions introduced by C1 are gone.
  ---------------------------------------------------------------------
  if to_regprocedure(
       'public.apply_inventory_movement(uuid, public.inventory_movement_type, integer, public.inventory_disposition, uuid, uuid, uuid, text)'
     ) is not null then
    raise exception 'AC6 FAIL: apply_inventory_movement still exists';
  end if;

  if to_regprocedure(
       'public.receive_planned_receipt(uuid, integer, uuid, text)'
     ) is not null then
    raise exception 'AC6 FAIL: receive_planned_receipt still exists';
  end if;

  ---------------------------------------------------------------------
  -- customers is back to its baseline columns.
  ---------------------------------------------------------------------
  if not exists (
    select 1 from information_schema.columns
     where table_schema = 'public' and table_name = 'customers'
       and column_name = 'address_line_1'
  ) then
    raise exception 'AC6 FAIL: customers.address_line_1 was not restored';
  end if;

  foreach restored in array array['address_line_2', 'city', 'state', 'postal_code']
  loop
    if not exists (
      select 1 from information_schema.columns
       where table_schema = 'public' and table_name = 'customers'
         and column_name = restored
    ) then
      raise exception 'AC6 FAIL: customers.% was not restored', restored;
    end if;
  end loop;

  foreach removed in array array['status', 'bill_address_line_1']
  loop
    if exists (
      select 1 from information_schema.columns
       where table_schema = 'public' and table_name = 'customers'
         and column_name = removed
    ) then
      raise exception 'AC6 FAIL: customers.% was not removed', removed;
    end if;
  end loop;

  ---------------------------------------------------------------------
  -- inventory_items is back to its baseline columns.
  ---------------------------------------------------------------------
  foreach removed in array array[
    'quantity_committed', 'quantity_available', 'deactivated_at',
    'deactivated_by', 'flavor_id', 'container_size_id'
  ]
  loop
    if exists (
      select 1 from information_schema.columns
       where table_schema = 'public' and table_name = 'inventory_items'
         and column_name = removed
    ) then
      raise exception 'AC6 FAIL: inventory_items.% was not removed', removed;
    end if;
  end loop;

  ---------------------------------------------------------------------
  -- The baseline itself is untouched.
  ---------------------------------------------------------------------
  if to_regclass('public.customers') is null
     or to_regclass('public.orders') is null
     or to_regclass('public.inventory_items') is null
     or to_regprocedure('public.set_updated_at()') is null then
    raise exception 'AC6 FAIL: a baseline object is missing after the rollback';
  end if;
end $$;

commit;
