-- SQL assertions for ticket C3 — Order entry
-- (docs/audit/issues/C3-orders-module.md).
--
-- Run against a database that has backend/db/init/01_schema.sql,
-- 02_20261202_c1_schema_expansion.sql, 03_20261202_c4_shipments.sql and
-- 04_20261202_c3_orders.sql applied. Each failure raises an exception naming
-- the acceptance criterion it breaks, so a plain `psql -f` is enough.
--
--   bash backend/db/verify/verify_c3_schema.sh
--
-- The fixtures carry a per-run suffix so the file can be run more than once
-- against the same database — the harness applies the migration, rolls it
-- back and then applies it again to prove the round trip.
begin;

do $$
declare
  v_run text := replace(gen_random_uuid()::text, '-', '');
  v_org uuid;
  v_user uuid;
  v_flavor uuid;
  v_size uuid;
  v_customer uuid;
  v_item uuid;
  v_order uuid;
  v_order_item uuid;
  v_reservation uuid;
  v_count integer;
  v_raised boolean;
begin
  ---------------------------------------------------------------------
  -- Fixtures
  ---------------------------------------------------------------------
  insert into public.organizations (name)
  values ('C3 Assertion Org ' || v_run)
  returning id into v_org;

  insert into public.users (email, password_hash)
  values ('c3-assert-' || v_run || '@example.test', 'not-a-real-hash')
  returning id into v_user;

  insert into public.profiles (id, org_id, full_name, role)
  values (v_user, v_org, 'C3 Actor', 'admin');

  insert into public.product_flavors (name)
  values ('C3 Vanilla ' || v_run)
  returning id into v_flavor;

  insert into public.container_sizes (name)
  values ('C3 Quart ' || v_run)
  returning id into v_size;

  insert into public.customers (org_id, name, status)
  values (v_org, 'C3 Creamery', 'ok')
  returning id into v_customer;

  insert into public.inventory_items
    (sku, name, quantity_on_hand, unit_price, flavor_id, container_size_id)
  values ('C3-' || v_run, 'C3 Quart Case', 100, 25.00, v_flavor, v_size)
  returning id into v_item;

  insert into public.orders (org_id, customer_id, status)
  values (v_org, v_customer, 'processing')
  returning id into v_order;

  insert into public.order_items (order_id, inventory_item_id, quantity, unit_price)
  values (v_order, v_item, 4, 25.00)
  returning id into v_order_item;

  ---------------------------------------------------------------------
  -- AC1 — orders carries the C3 dates, shipping type and totals.
  ---------------------------------------------------------------------
  select count(*) into v_count
    from information_schema.columns
   where table_schema = 'public' and table_name = 'orders'
     and column_name in (
       'requested_shipping_type', 'requested_receipt_date',
       'expected_ship_date', 'subtotal_amount', 'shipping_cost',
       'billed_shipping_amount', 'shipping_adjustment_amount',
       'total_amount', 'payment_received_at'
     );
  if v_count <> 9 then
    raise exception 'AC1 FAIL: orders is missing a C3 column (% of 9 present)', v_count;
  end if;

  if not exists (
    select 1 from information_schema.columns
     where table_schema = 'public' and table_name = 'orders'
       and column_name = 'total_amount' and is_nullable = 'NO'
  ) then
    raise exception 'AC1 FAIL: orders.total_amount must be not null';
  end if;

  ---------------------------------------------------------------------
  -- AC2 — a reservation is a per-line, auditable claim on stock.
  ---------------------------------------------------------------------
  if to_regclass('public.inventory_reservations') is null then
    raise exception 'AC2 FAIL: inventory_reservations does not exist';
  end if;

  if not exists (select 1 from pg_type where typname = 'reservation_status') then
    raise exception 'AC2 FAIL: reservation_status enum does not exist';
  end if;

  insert into public.inventory_reservations
    (order_id, order_item_id, inventory_item_id, quantity)
  values (v_order, v_order_item, v_item, 4)
  returning id into v_reservation;

  -- One reservation per order line.
  begin
    insert into public.inventory_reservations
      (order_id, order_item_id, inventory_item_id, quantity)
    values (v_order, v_order_item, v_item, 1);
    raise exception 'AC2 FAIL: a second reservation for the same order line was accepted';
  exception when unique_violation then
    null;
  end;

  -- consumed_quantity can never exceed the reserved quantity.
  v_raised := false;
  begin
    update public.inventory_reservations
       set consumed_quantity = 5
     where id = v_reservation;
  exception when check_violation then
    v_raised := true;
  end;
  if not v_raised then
    raise exception 'AC2 FAIL: consumed_quantity > quantity was accepted';
  end if;

  -- A released reservation must carry released_at.
  v_raised := false;
  begin
    update public.inventory_reservations
       set status = 'released'
     where id = v_reservation;
  exception when check_violation then
    v_raised := true;
  end;
  if not v_raised then
    raise exception 'AC2 FAIL: released without released_at was accepted';
  end if;

  update public.inventory_reservations
     set status = 'released', released_at = now()
   where id = v_reservation;

  -- A consumed reservation must have consumed the whole quantity.
  v_raised := false;
  begin
    update public.inventory_reservations
       set status = 'consumed', released_at = null, consumed_quantity = 1
     where id = v_reservation;
  exception when check_violation then
    v_raised := true;
  end;
  if not v_raised then
    raise exception 'AC2 FAIL: consumed with a partial quantity was accepted';
  end if;

  ---------------------------------------------------------------------
  -- AC3 — order_payments records the date(s) and amount(s) received.
  ---------------------------------------------------------------------
  if to_regclass('public.order_payments') is null then
    raise exception 'AC3 FAIL: order_payments does not exist';
  end if;

  insert into public.order_payments (order_id, amount, received_on, recorded_by)
  values (v_order, 50.00, current_date, v_user);

  insert into public.order_payments (order_id, amount, received_on, recorded_by)
  values (v_order, 25.00, current_date, v_user);

  select count(*) into v_count from public.order_payments where order_id = v_order;
  if v_count <> 2 then
    raise exception 'AC3 FAIL: multiple payments were not recorded (% rows)', v_count;
  end if;

  v_raised := false;
  begin
    insert into public.order_payments (order_id, amount, received_on)
    values (v_order, -1.00, current_date);
  exception when check_violation then
    v_raised := true;
  end;
  if not v_raised then
    raise exception 'AC3 FAIL: a negative payment amount was accepted';
  end if;

  -- ORD-015's milestone column is writable on the order.
  update public.orders set payment_received_at = now() where id = v_order;
end;
$$;

commit;
