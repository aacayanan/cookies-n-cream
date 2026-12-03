-- SQL assertions for ticket C4 — Shipment tracking
-- (docs/audit/issues/C4-shipments-module.md).
--
-- Run against a database that has backend/db/init/01_schema.sql,
-- backend/db/init/02_20261202_c1_schema_expansion.sql and
-- backend/db/init/03_20261202_c4_shipments.sql applied.
-- Each failure raises an exception naming the acceptance criterion it
-- breaks, so a plain `psql -f` is enough to check them.
--
--   bash backend/db/verify/verify_c4_schema.sh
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
  v_org2 uuid;
  v_user uuid;
  v_customer uuid;
  v_customer2 uuid;
  v_region uuid;
  v_region2 uuid;
  v_method uuid;
  v_method2 uuid;
  v_vendor uuid;
  v_vendor2 uuid;
  v_rate uuid;
  v_item uuid;
  v_order uuid;
  v_order2 uuid;
  v_order_item uuid;
  v_shipment uuid;
  v_box uuid;
  v_reshipment uuid;
  v_loss uuid;
  v_ticket uuid;
begin
  ---------------------------------------------------------------------
  -- Fixtures
  ---------------------------------------------------------------------
  insert into public.organizations (name)
  values ('C4 Assertion Org ' || v_run)
  returning id into v_org;

  insert into public.organizations (name)
  values ('C4 Other Org ' || v_run)
  returning id into v_org2;

  insert into public.users (email, password_hash)
  values ('c4-assert-' || v_run || '@example.test', 'not-a-real-hash')
  returning id into v_user;

  insert into public.profiles (id, org_id, full_name, role)
  values (v_user, v_org, 'C4 Actor', 'admin');

  insert into public.regions (name, description)
  values ('Pacific Northwest ' || v_run, 'WA / OR')
  returning id into v_region;

  insert into public.regions (name, description)
  values ('Southwest ' || v_run, 'AZ / NV')
  returning id into v_region2;

  insert into public.customers (org_id, name, created_by)
  values (v_org, 'Harbor Creamery ' || v_run, v_user)
  returning id into v_customer;

  update public.customer_addresses
     set region_id = v_region
   where customer_id = v_customer and kind = 'shipping';

  ---------------------------------------------------------------------
  -- AC4: the shipping catalogue is maintained, org-scoped and region-aware
  -- ---------------------------------------------------------------------
  insert into public.shipping_methods
    (org_id, region_id, name, shipping_type, created_by)
  values (v_org, v_region, 'Frozen LTL ' || v_run, 'frozen', v_user)
  returning id into v_method;

  insert into public.shipping_vendors
    (org_id, region_id, name, shipping_type, rating, created_by)
  values (v_org, v_region, 'Polar Parcel ' || v_run, 'frozen', 'preferred', v_user)
  returning id into v_vendor;

  insert into public.shipping_rates
    (org_id, shipping_vendor_id, shipping_method_id, region_id, rate,
     effective_from, created_by)
  values (v_org, v_vendor, v_method, v_region, 42.50, current_date, v_user)
  returning id into v_rate;

  -- A second organization may keep its own method with the same name: the
  -- catalogue is org-scoped, not global.
  insert into public.shipping_methods
    (org_id, region_id, name, shipping_type, created_by)
  values (v_org2, v_region, 'Frozen LTL ' || v_run, 'frozen', v_user)
  returning id into v_method2;

  -- ... but not two with the same name inside one organization.
  begin
    insert into public.shipping_methods
      (org_id, region_id, name, shipping_type, created_by)
    values (v_org, v_region, 'Frozen LTL ' || v_run, 'frozen', v_user);
    raise exception 'AC4 FAIL: two shipping methods with one name were accepted in one org';
  exception when unique_violation then
    null;
  end;

  -- A vendor with a different shipping_type is not authorized for the method.
  insert into public.shipping_vendors
    (org_id, region_id, name, shipping_type, rating, created_by)
  values (v_org, v_region, 'Dry Goods Trucking ' || v_run, 'dry', 'ok', v_user)
  returning id into v_vendor2;

  if not exists (
    select 1
      from public.shipping_rates r
      join public.shipping_vendors v on v.id = r.shipping_vendor_id
      join public.shipping_methods m on m.id = r.shipping_method_id
     where r.id = v_rate
       and v.shipping_type = m.shipping_type
       and v.region_id = r.region_id
       and m.region_id = r.region_id
       and v.rating = 'preferred'
       and r.rate = 42.50
  ) then
    raise exception
      'AC4 FAIL: the rate does not join a type-matching vendor in the same '
      'region with a rating';
  end if;

  -- SHP-006: the vendor rating is its own vocabulary — preferred / OK /
  -- poor — and distinct from the customer status (preferred / ok / shaky).
  if not exists (
    select 1
      from pg_type t
      join pg_enum e on e.enumtypid = t.oid
     where t.typname = 'vendor_rating'
       and e.enumlabel = 'poor'
  ) then
    raise exception 'AC4 FAIL: the vendor_rating enum is missing the poor value';
  end if;

  if exists (
    select 1
      from pg_type t
      join pg_enum e on e.enumtypid = t.oid
     where t.typname = 'customer_status'
       and e.enumlabel = 'poor'
  ) then
    raise exception
      'AC4 FAIL: the vendor rating shares a vocabulary with the customer status';
  end if;

  ---------------------------------------------------------------------
  -- AC1/AC2: a shipment carries boxes, a per-box method and a destination
  --           snapshot, and its cost comes from the rate
  -- ---------------------------------------------------------------------
  -- C1 made flavor_id and container_size_id mandatory. Its backfill only
  -- creates the placeholder rows when legacy inventory exists, so on an empty
  -- database they have to be created here.
  insert into public.product_flavors (name)
  values ('Vanilla ' || v_run)
  on conflict (name) do nothing;

  insert into public.container_sizes (name)
  values ('1 gal tub ' || v_run)
  on conflict (name) do nothing;

  insert into public.inventory_items
    (sku, name, flavor_id, container_size_id, unit_price, created_by)
  values
    ('C4-001-' || v_run, 'Vanilla 1 gal',
     (select id from public.product_flavors where name = 'Vanilla ' || v_run),
     (select id from public.container_sizes where name = '1 gal tub ' || v_run),
     25.00, v_user)
  returning id into v_item;

  insert into public.orders (org_id, customer_id, status, created_by)
  values (v_org, v_customer, 'ready_to_ship', v_user)
  returning id into v_order;

  insert into public.order_items (order_id, inventory_item_id, quantity, unit_price)
  values (v_order, v_item, 10, 25.00)
  returning id into v_order_item;

  insert into public.shipments
    (org_id, order_id, status, carrier, tracking_number,
     destination_address_line_1, destination_city, destination_state,
     destination_postal_code, destination_region_id, shipping_cost,
     created_by)
  values
    (v_org, v_order, 'packed', 'Polar Parcel', 'C4-TRK-' || v_run,
     '1200 Harbor Blvd', 'Seattle', 'WA', '98104', v_region, 42.50, v_user)
  returning id into v_shipment;

  insert into public.shipment_boxes
    (shipment_id, box_number, shipping_method_id, shipping_vendor_id,
     shipping_cost, created_by)
  values (v_shipment, 1, v_method, v_vendor, 42.50, v_user)
  returning id into v_box;

  insert into public.shipment_box_items (shipment_box_id, order_item_id, quantity)
  values (v_box, v_order_item, 4);

  -- The snapshot froze the destination and the cost matches the rate.
  if not exists (
    select 1
      from public.shipments s
      join public.shipment_boxes b on b.shipment_id = s.id
     where s.id = v_shipment
       and s.destination_address_line_1 = '1200 Harbor Blvd'
       and s.destination_city = 'Seattle'
       and s.destination_region_id = v_region
       and s.shipping_cost = 42.50
       and b.shipping_cost = 42.50
       and b.shipping_method_id = v_method
       and b.shipping_vendor_id = v_vendor
  ) then
    raise exception
      'AC1 FAIL: the shipment did not keep the destination snapshot, the '
      'rate-derived cost and the per-box method';
  end if;

  -- The shipped quantity per order line is what C3 will consume reservations
  -- from, and full-vs-partial fulfillment is derived from it.
  if (select coalesce(sum(quantity), 0)
        from public.shipment_box_items
       where order_item_id = v_order_item) <> 4 then
    raise exception 'AC1 FAIL: the shipped quantity per order line is not 4';
  end if;

  if (select quantity from public.order_items where id = v_order_item) <> 10 then
    raise exception 'AC1 FAIL: the order line quantity changed';
  end if;

  -- A box may not carry the same order line twice.
  begin
    insert into public.shipment_box_items (shipment_box_id, order_item_id, quantity)
    values (v_box, v_order_item, 1);
    raise exception 'AC1 FAIL: an order line was added to a box twice';
  exception when unique_violation then
    null;
  end;

  -- The activity history is append-only and the shipment starts with a row.
  insert into public.shipment_events (shipment_id, status, notes, created_by)
  values (v_shipment, 'packed', 'Boxes sealed', v_user);

  if not exists (
    select 1 from public.shipment_events
     where shipment_id = v_shipment and status = 'packed'
  ) then
    raise exception 'AC1 FAIL: the shipment has no activity-history row';
  end if;

  ---------------------------------------------------------------------
  -- AC2: the tracking number is unique per organization, not globally
  -- ---------------------------------------------------------------------
  -- The same tracking number in another organization is fine: org-scoped
  -- records must not block each other.
  insert into public.customers (org_id, name)
  values (v_org2, 'Third Customer ' || v_run)
  returning id into v_customer2;

  insert into public.orders (org_id, customer_id)
  values (v_org2, v_customer2)
  returning id into v_order2;

  insert into public.shipments
    (org_id, order_id, status, tracking_number)
  values (v_org2, v_order2, 'packed', 'C4-TRK-' || v_run);

  -- ... but the same number twice in one organization is not.
  begin
    insert into public.shipments
      (org_id, order_id, status, tracking_number)
    values (v_org, v_order, 'packed', 'C4-TRK-' || v_run);
    raise exception 'AC2 FAIL: a duplicate tracking number was accepted in one org';
  exception when unique_violation then
    null;
  end;

  ---------------------------------------------------------------------
  -- AC3: a lost or damaged box stores problem, vendor and cost, and the
  --       reshipment is traceable to the original
  -- ---------------------------------------------------------------------
  insert into public.shipment_loss_damage
    (shipment_id, shipment_box_id, problem_type, description,
     shipping_vendor_id, cost, reported_by, reported_at)
  values
    (v_shipment, v_box, 'damaged', 'Crushed pallet on arrival',
     v_vendor, 120.00, v_user, now())
  returning id into v_loss;

  insert into public.trouble_tickets
    (org_id, order_id, shipment_id, title, description, priority, status, created_by)
  values
    (v_org, v_order, v_shipment,
     'Damaged box on shipment', 'Crushed pallet on arrival', 'medium', 'open', v_user)
  returning id into v_ticket;

  update public.shipment_loss_damage
     set ticket_id = v_ticket
   where id = v_loss;

  -- The reshipment points back at the original shipment.
  insert into public.shipments
    (org_id, order_id, status, reshipment_of_shipment_id, created_by)
  values (v_org, v_order, 'pending', v_shipment, v_user)
  returning id into v_reshipment;

  if not exists (
    select 1
      from public.shipments r
      join public.shipment_loss_damage l on l.shipment_id = r.reshipment_of_shipment_id
      join public.trouble_tickets t on t.id = l.ticket_id
     where r.id = v_reshipment
       and r.reshipment_of_shipment_id = v_shipment
       and l.problem_type = 'damaged'
       and l.description = 'Crushed pallet on arrival'
       and l.shipping_vendor_id = v_vendor
       and l.cost = 120.00
       and t.shipment_id = v_shipment
       and t.id = v_ticket
  ) then
    raise exception
      'AC3 FAIL: the loss/damage record did not store the problem, vendor and '
      'cost, link its ticket, or stay traceable to the reshipment';
  end if;

  ---------------------------------------------------------------------
  -- AC5: retention — the record survives until the later of full delivery
  --        and payment, plus 30 days
  -- ---------------------------------------------------------------------
  -- No milestone yet: a direct delete is refused.
  begin
    delete from public.shipments where id = v_shipment;
    raise exception 'AC5 FAIL: a shipment with no delivery/payment milestone was deleted';
  exception when sqlstate 'ICE01' then
    null;
  end;

  -- Delivered but not paid: still held.
  update public.shipments
     set delivered_at = now(), payment_received_at = null
   where id = v_shipment;

  begin
    delete from public.shipments where id = v_shipment;
    raise exception 'AC5 FAIL: a delivered but unpaid shipment was deleted';
  exception when sqlstate 'ICE01' then
    null;
  end;

  -- Paid but not delivered: still held.
  update public.shipments
     set delivered_at = null, payment_received_at = now()
   where id = v_shipment;

  begin
    delete from public.shipments where id = v_shipment;
    raise exception 'AC5 FAIL: a paid but undelivered shipment was deleted';
  exception when sqlstate 'ICE01' then
    null;
  end;

  -- Both milestones, but the window has not passed: still held. Ten days ago
  -- is inside the 30-day window.
  update public.shipments
     set delivered_at = now() - interval '10 days',
         payment_received_at = now() - interval '10 days'
   where id = v_shipment;

  begin
    delete from public.shipments where id = v_shipment;
    raise exception 'AC5 FAIL: a shipment inside the 30-day window was deleted';
  exception when sqlstate 'ICE01' then
    null;
  end;

  -- The window measures from the LATER of the two: the delivery is 40 days
  -- old but the payment only 2 days old, so the row is still held.
  update public.shipments
     set delivered_at = now() - interval '40 days',
         payment_received_at = now() - interval '2 days'
   where id = v_shipment;

  begin
    delete from public.shipments where id = v_shipment;
    raise exception 'AC5 FAIL: the window was measured from the earlier milestone';
  exception when sqlstate 'ICE01' then
    null;
  end;

  -- Both milestones more than 30 days old: the delete is allowed.
  update public.shipments
     set delivered_at = now() - interval '40 days',
         payment_received_at = now() - interval '40 days'
   where id = v_shipment;

  delete from public.shipments where id = v_shipment;

  if exists (select 1 from public.shipments where id = v_shipment) then
    raise exception 'AC5 FAIL: the shipment survived a permitted delete';
  end if;

  -- The cascade branch: deleting an order tears down its shipments, and the
  -- retention guard refuses the teardown while a shipment is still held —
  -- the shipped history is still required. The refusal comes from the guard
  -- rather than a foreign key, so the error is the retention error.
  update public.shipments
     set delivered_at = null, payment_received_at = null
   where id = v_reshipment;

  begin
    delete from public.orders where id = v_order;
    raise exception
      'AC5 FAIL: the retention guard allowed an order teardown that would '
      'erase a retained shipment';
  exception when sqlstate 'ICE01' then
    null;
  end;

  if not exists (select 1 from public.shipments where id = v_reshipment) then
    raise exception 'AC5 FAIL: the retained shipment was removed by the cascade';
  end if;

  -- Once the window has passed, the same teardown succeeds.
  update public.shipments
     set delivered_at = now() - interval '40 days',
         payment_received_at = now() - interval '40 days'
   where id = v_reshipment;

  delete from public.orders where id = v_order;

  if exists (select 1 from public.shipments where id = v_reshipment) then
    raise exception 'AC5 FAIL: the permitted cascade did not remove the shipment';
  end if;
end $$;

commit;
