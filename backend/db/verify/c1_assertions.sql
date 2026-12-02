-- SQL assertions for ticket C1 — Schema expansion
-- (docs/audit/issues/C1-schema-foundations.md).
--
-- Run against a database that has backend/db/init/01_schema.sql and
-- backend/db/init/02_20261202_c1_schema_expansion.sql applied.
-- Each failure raises an exception naming the acceptance criterion it
-- breaks, so a plain `psql -f` is enough to check them.
--
--   bash backend/db/verify/verify_c1_schema.sh
--
-- The fixtures carry a per-run suffix so the file can be run more than once
-- against the same database — the harness applies the migration, rolls it
-- back and then applies it again to prove the round trip.
--
begin;

do $$
declare
  v_run text := replace(gen_random_uuid()::text, '-', '');
  v_org uuid;
  v_user uuid;
  v_customer uuid;
  v_flavor uuid;
  v_size uuid;
  v_item uuid;
  v_receipt uuid;
  v_order uuid;
  v_available integer;
  v_status public.planned_receipt_status;
  v_affected bigint;
begin
  ---------------------------------------------------------------------
  -- Fixtures
  ---------------------------------------------------------------------
  insert into public.organizations (name)
  values ('C1 Assertion Org ' || v_run)
  returning id into v_org;

  insert into public.users (email, password_hash)
  values ('c1-assert-' || v_run || '@example.test', 'not-a-real-hash')
  returning id into v_user;

  insert into public.profiles (id, org_id, full_name, role)
  values (v_user, v_org, 'C1 Actor', 'admin');

  insert into public.product_flavors (name)
  values ('Vanilla ' || v_run)
  returning id into v_flavor;

  insert into public.container_sizes (name)
  values ('1 gal tub ' || v_run)
  returning id into v_size;

  ---------------------------------------------------------------------
  -- AC2: distinct shipping/billing addresses and a customer status
  ---------------------------------------------------------------------
  insert into public.customers (org_id, name, status, created_by)
  values (v_org, 'Mary-Jane Smith-Lee', 'preferred', v_user)
  returning id into v_customer;

  insert into public.customer_addresses
    (customer_id, kind, address_line_1, city, state, postal_code)
  values
    (v_customer, 'shipping', '1200 Harbor Blvd', 'Seattle', 'WA', '98104'),
    (v_customer, 'billing', '88 Industrial Way', 'Portland', 'OR', '97203');

  if not exists (
    select 1
      from public.customers c
      join public.customer_addresses s
        on s.customer_id = c.id and s.kind = 'shipping'
      join public.customer_addresses b
        on b.customer_id = c.id and b.kind = 'billing'
     where c.id = v_customer
       and c.name = 'Mary-Jane Smith-Lee'
       and c.status = 'preferred'
       and s.address_line_1 = '1200 Harbor Blvd'
       and b.address_line_1 = '88 Industrial Way'
  ) then
    raise exception
      'AC2 FAIL: customer did not keep distinct shipping/billing addresses, '
      'a preferred status, and a verbatim hyphenated name';
  end if;

  -- The two address kinds must stay distinguishable: a customer may not
  -- accumulate two shipping addresses.
  begin
    insert into public.customer_addresses
      (customer_id, kind, address_line_1)
    values (v_customer, 'shipping', '999 Duplicate St');
    raise exception 'AC2 FAIL: a second shipping address was accepted';
  exception when unique_violation then
    null;
  end;

  -- UT-027: the status enum rejects anything outside preferred/ok/shaky.
  begin
    insert into public.customers (org_id, name, status)
    values (v_org, 'Bad Status Co', 'vip');
    raise exception 'AC2 FAIL: an invalid customer status was accepted';
  exception when invalid_text_representation then
    null;
  end;

  ---------------------------------------------------------------------
  -- AC3: an inventory change records who and when, and removals keep
  --       their history
  ---------------------------------------------------------------------
  -- Stock is only ever added through the ledger, so the opening balance
  -- arrives as a receipt movement rather than as a direct write to
  -- quantity_on_hand.
  insert into public.inventory_items
    (sku, name, flavor_id, container_size_id, unit_price, created_by)
  values ('C1-001-' || v_run, 'Vanilla 1 gal', v_flavor, v_size, 25.00, v_user)
  returning id into v_item;

  perform public.apply_inventory_movement(
    v_item, 'receipt', 10, null, v_user, null, null, 'opening balance'
  );

  perform public.apply_inventory_movement(
    v_item, 'adjustment', -3, 'defective', v_user, null, null, 'crushed pallet'
  );

  if not exists (
    select 1
      from public.inventory_movements
     where inventory_item_id = v_item
       and movement_type = 'adjustment'
       and quantity_delta = -3
       and disposition = 'defective'
       and created_by = v_user
       and occurred_at is not null
  ) then
    raise exception
      'AC3 FAIL: the movement did not record the actor, the time, the delta '
      'and the disposition';
  end if;

  if (select quantity_on_hand from public.inventory_items where id = v_item) <> 7 then
    raise exception 'AC3 FAIL: on-hand was not reduced by the removal';
  end if;

  -- The counter and the ledger must agree.
  if (select quantity_on_hand from public.inventory_items where id = v_item)
     <> (
       select coalesce(sum(quantity_delta), 0)
         from public.inventory_movements
        where inventory_item_id = v_item
     ) then
    raise exception 'AC3 FAIL: on-hand does not agree with the movement ledger';
  end if;

  -- Retiring the product keeps the removal history.
  update public.inventory_items
     set is_active = false, deactivated_at = now(), deactivated_by = v_user
   where id = v_item;

  if not exists (
    select 1 from public.inventory_movements
     where inventory_item_id = v_item and disposition = 'defective'
  ) then
    raise exception 'AC3 FAIL: removal history was not preserved';
  end if;

  if (select deactivated_by from public.inventory_items where id = v_item) <> v_user then
    raise exception 'AC3 FAIL: the catalogue retirement was not attributed to a user';
  end if;

  ---------------------------------------------------------------------
  -- AC4: available stock is distinguishable from committed stock
  ---------------------------------------------------------------------
  update public.inventory_items
     set quantity_committed = 4
   where id = v_item;

  select quantity_available into v_available
    from public.inventory_items where id = v_item;

  if v_available <> 3 then
    raise exception
      'AC4 FAIL: available stock is not on-hand minus committed (expected 3, got %)',
      v_available;
  end if;

  -- Committed stock may not exceed physical stock.
  begin
    update public.inventory_items
       set quantity_committed = 99
     where id = v_item;
    raise exception 'AC4 FAIL: committed stock was allowed to exceed on-hand';
  exception when check_violation then
    null;
  end;

  -- The conditional-update pattern C3 reserves stock with must only
  -- succeed when there is enough available stock.
  update public.inventory_items
     set quantity_committed = quantity_committed + 3
   where id = v_item
     and quantity_on_hand - quantity_committed >= 3;
  get diagnostics v_affected = row_count;
  if v_affected <> 1 then
    raise exception 'AC4 FAIL: a reservation of the last available units was refused';
  end if;

  update public.inventory_items
     set quantity_committed = quantity_committed + 1
   where id = v_item
     and quantity_on_hand - quantity_committed >= 1;
  get diagnostics v_affected = row_count;
  if v_affected <> 0 then
    raise exception 'AC4 FAIL: a reservation succeeded with no available stock';
  end if;

  ---------------------------------------------------------------------
  -- AC5: a planned receipt has an expected date and converts to actual stock
  ---------------------------------------------------------------------
  -- The expected date is required.
  begin
    insert into public.planned_receipts (inventory_item_id, expected_quantity)
    values (v_item, 12);
    raise exception 'AC5 FAIL: a planned receipt was accepted without an expected date';
  exception when not_null_violation then
    null;
  end;

  insert into public.planned_receipts
    (inventory_item_id, expected_date, expected_quantity, created_by)
  values (v_item, current_date + 7, 12, v_user)
  returning id into v_receipt;

  perform public.receive_planned_receipt(v_receipt, 12, v_user, 'goods arrived');

  select status into v_status from public.planned_receipts where id = v_receipt;
  if v_status <> 'received' then
    raise exception 'AC5 FAIL: the planned receipt was not converted';
  end if;

  if (select received_quantity from public.planned_receipts where id = v_receipt) <> 12 then
    raise exception 'AC5 FAIL: the converted receipt did not record what was received';
  end if;

  if (select received_at from public.planned_receipts where id = v_receipt) is null then
    raise exception 'AC5 FAIL: the converted receipt did not record when it was received';
  end if;

  if (select quantity_on_hand from public.inventory_items where id = v_item) <> 19 then
    raise exception 'AC5 FAIL: the converted receipt did not add stock';
  end if;

  if not exists (
    select 1 from public.inventory_movements
     where planned_receipt_id = v_receipt
       and movement_type = 'receipt'
       and quantity_delta = 12
       and created_by = v_user
  ) then
    raise exception 'AC5 FAIL: the conversion did not write a linked receipt movement';
  end if;

  -- A receipt cannot be converted twice.
  begin
    perform public.receive_planned_receipt(v_receipt, 12, v_user);
    raise exception 'AC5 FAIL: the planned receipt was converted twice';
  exception when check_violation then
    null;
  end;

  ---------------------------------------------------------------------
  -- INV-008: a shipped disposition must name its order
  ---------------------------------------------------------------------
  begin
    perform public.apply_inventory_movement(
      v_item, 'shipment', -1, 'shipped', v_user, null, null, 'no order given'
    );
    raise exception 'INV-008 FAIL: a shipped disposition was accepted without an order';
  exception when invalid_parameter_value then
    null;
  end;

  insert into public.orders (org_id, customer_id, created_by)
  values (v_org, v_customer, v_user)
  returning id into v_order;

  perform public.apply_inventory_movement(
    v_item, 'shipment', -1, 'shipped', v_user, v_order, null, 'against an order'
  );

  if not exists (
    select 1 from public.inventory_movements
     where inventory_item_id = v_item
       and disposition = 'shipped'
       and order_id = v_order
  ) then
    raise exception 'INV-008 FAIL: the shipped disposition did not keep its order';
  end if;
end $$;

commit;
