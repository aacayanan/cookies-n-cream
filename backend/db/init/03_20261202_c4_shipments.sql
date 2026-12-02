-- C4 — Shipment tracking: boxes, shipping catalogue, loss/damage, reshipment,
-- destination snapshot and the retention rule.
--
-- Applies on top of 01_schema.sql (baseline) and
-- 02_20261202_c1_schema_expansion.sql (C1). Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/init/03_20261202_c4_shipments.sql
--
-- Conventions followed (see backend/db/init/README.md):
--   * enum type names public.<singular>_<suffix>, values lowercase snake_case
--   * index names <table>_<column>_idx, trigger names <table>_<suffix>
--   * business tables carry org_id; reference lists that describe the supplier's
--     own arrangements are global, like product_flavors
--   * actor foreign keys are on delete set null so history survives user
--     deletion; referenced business rows are on delete restrict
--
-- Requirement coverage: SHP-001..SHP-011, SHP-014, GEN-030, NB-004.
-- SHP-012/013 (reports) and SHP-009's ticket lifecycle land with C6/C5; the
-- data SHP-009 needs (a linked trouble_tickets row) is written by the API.
begin;

-- ===========================================================================
-- 1. Enums
-- ===========================================================================

-- SHP-006: a vendor rating is preferred / OK / poor. This is deliberately a
-- separate type from customer_status (preferred / ok / shaky): the class text
-- says the ratings are distinct from customer statuses, and sharing an enum
-- would make the two vocabularies drift into each other.
create type public.vendor_rating as enum ('preferred', 'ok', 'poor');

-- SHP-008: a shipment box is either lost or damaged.
create type public.shipment_loss_damage_type as enum ('lost', 'damaged');

-- ===========================================================================
-- 2. Regions — the maintained destination-region list (SHP-004)
-- ===========================================================================

-- Global reference data, like product_flavors: a region is geography, not one
-- organization's commercial arrangement, and a per-org region list would make
-- the catalogue referentially ambiguous. Readable by every authenticated user;
-- writable by any organization's admin (the same treatment product_flavors gets).
create table public.regions (
  id uuid primary key default gen_random_uuid(),
  name text not null unique check (btrim(name) <> ''),
  description text,
  sort_order integer not null default 0,
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger regions_set_updated_at
before update on public.regions
for each row execute function public.set_updated_at();

create index regions_created_by_idx
  on public.regions(created_by);

-- A customer address carries the region it ships to, so the shipping options
-- offered for an order follow the destination (SHP-004).
alter table public.customer_addresses
  add column region_id uuid references public.regions(id) on delete set null;

create index customer_addresses_region_id_idx
  on public.customer_addresses(region_id);

-- ===========================================================================
-- 3. Shipping catalogue — methods, vendors, rates (SHP-004/005/006)
-- ===========================================================================

-- Org-scoped: a shipping method is one organization's arrangement with its
-- carriers, not supplier-wide reference data. Scoping follows the DEC-002
-- org-scoped revision, so one organization's admin cannot edit another's list.
--
-- shipping_type is the admin-maintained type (frozen, refrigerated, parcel …).
-- It is the vendor's authorization key: a vendor may carry a method when the
-- two types agree (see shipping_rates below).
create table public.shipping_methods (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.organizations(id) on delete restrict,
  region_id uuid not null references public.regions(id) on delete restrict,
  name text not null check (btrim(name) <> ''),
  shipping_type text not null check (btrim(shipping_type) <> ''),
  description text,
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (org_id, name)
);

create trigger shipping_methods_set_updated_at
before update on public.shipping_methods
for each row execute function public.set_updated_at();

create index shipping_methods_org_id_idx
  on public.shipping_methods(org_id);
create index shipping_methods_region_id_idx
  on public.shipping_methods(region_id);
create index shipping_methods_created_by_idx
  on public.shipping_methods(created_by);

-- SHP-005: authorized shipping vendors by shipping type and geographic region.
-- SHP-006: the rating is preferred / OK / poor.
create table public.shipping_vendors (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.organizations(id) on delete restrict,
  region_id uuid not null references public.regions(id) on delete restrict,
  name text not null check (btrim(name) <> ''),
  shipping_type text not null check (btrim(shipping_type) <> ''),
  rating public.vendor_rating not null default 'ok',
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (org_id, name)
);

create trigger shipping_vendors_set_updated_at
before update on public.shipping_vendors
for each row execute function public.set_updated_at();

create index shipping_vendors_org_id_idx
  on public.shipping_vendors(org_id);
create index shipping_vendors_region_id_idx
  on public.shipping_vendors(region_id);
create index shipping_vendors_created_by_idx
  on public.shipping_vendors(created_by);

-- SHP-006: rates. A rate row is the authorization record: it names the
-- vendor, the method and the region, and carries the price. The API only
-- offers a vendor for a method when the vendor's shipping_type matches the
-- method's and a rate exists for the destination region.
create table public.shipping_rates (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.organizations(id) on delete restrict,
  shipping_vendor_id uuid not null references public.shipping_vendors(id) on delete restrict,
  shipping_method_id uuid not null references public.shipping_methods(id) on delete restrict,
  region_id uuid not null references public.regions(id) on delete restrict,
  rate numeric(12, 2) not null check (rate >= 0),
  effective_from date not null default current_date,
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (org_id, shipping_vendor_id, shipping_method_id, region_id, effective_from)
);

create trigger shipping_rates_set_updated_at
before update on public.shipping_rates
for each row execute function public.set_updated_at();

create index shipping_rates_org_id_idx
  on public.shipping_rates(org_id);
create index shipping_rates_vendor_id_idx
  on public.shipping_rates(shipping_vendor_id);
create index shipping_rates_method_id_idx
  on public.shipping_rates(shipping_method_id);
create index shipping_rates_region_id_idx
  on public.shipping_rates(region_id);
create index shipping_rates_created_by_idx
  on public.shipping_rates(created_by);

-- ===========================================================================
-- 4. Shipment boxes and their contents (SHP-002/003)
-- ===========================================================================

-- SHP-003: the shipping method is recorded per box rather than as one
-- undifferentiated carrier string on the order. A shipment may mix methods
-- and carriers — different boxes can travel by different routes.
--
-- shipping_cost is the charge incurred for this box. It is always derived
-- from the matching shipping_rates row, never accepted from the client (the
-- same rule C3 applies to order totals). C3 will bill it when an order is
-- modified or cancelled after shipment (ORD-014).
create table public.shipment_boxes (
  id uuid primary key default gen_random_uuid(),
  shipment_id uuid not null references public.shipments(id) on delete cascade,
  box_number integer not null check (box_number > 0),
  shipping_method_id uuid not null references public.shipping_methods(id) on delete restrict,
  shipping_vendor_id uuid not null references public.shipping_vendors(id) on delete restrict,
  shipping_cost numeric(12, 2) not null default 0 check (shipping_cost >= 0),
  notes text,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (shipment_id, box_number)
);

create trigger shipment_boxes_set_updated_at
before update on public.shipment_boxes
for each row execute function public.set_updated_at();

create index shipment_boxes_shipment_id_idx
  on public.shipment_boxes(shipment_id);
create index shipment_boxes_method_id_idx
  on public.shipment_boxes(shipping_method_id);
create index shipment_boxes_vendor_id_idx
  on public.shipment_boxes(shipping_vendor_id);
create index shipment_boxes_created_by_idx
  on public.shipment_boxes(created_by);

-- What each box actually contains, in order-line quantities.
--
-- This is the record C3 needs to consume reservations: the shipped quantity
-- per order line is sum(shipment_box_items.quantity), and whether a shipment
-- fully or partially fulfills its order is derived from comparing that sum
-- with order_items.quantity — so no stored flag can go stale.
--
-- order_item_id cascades rather than restricts so that tearing down an order
-- reaches the retention guard on shipments instead of failing first on a
-- foreign key. The guard then refuses the whole teardown while a shipment is
-- still inside its retention window, which is the honest answer: the shipped
-- history is still required.
create table public.shipment_box_items (
  id uuid primary key default gen_random_uuid(),
  shipment_box_id uuid not null references public.shipment_boxes(id) on delete cascade,
  order_item_id uuid not null references public.order_items(id) on delete cascade,
  quantity integer not null check (quantity > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (shipment_box_id, order_item_id)
);

create trigger shipment_box_items_set_updated_at
before update on public.shipment_box_items
for each row execute function public.set_updated_at();

create index shipment_box_items_box_id_idx
  on public.shipment_box_items(shipment_box_id);
create index shipment_box_items_order_item_id_idx
  on public.shipment_box_items(order_item_id);

-- ===========================================================================
-- 5. Lost and damaged boxes (SHP-008/009/010)
-- ===========================================================================

-- SHP-008: a lost or damaged box, the problem, the vendor and the cost.
-- ticket_id links the trouble ticket the API creates alongside the record
-- (SHP-009) — C5 will formalize the ticket's lifecycle and fields.
create table public.shipment_loss_damage (
  id uuid primary key default gen_random_uuid(),
  shipment_id uuid not null references public.shipments(id) on delete cascade,
  shipment_box_id uuid references public.shipment_boxes(id) on delete set null,
  problem_type public.shipment_loss_damage_type not null,
  description text not null check (btrim(description) <> ''),
  shipping_vendor_id uuid not null references public.shipping_vendors(id) on delete restrict,
  cost numeric(12, 2) not null check (cost >= 0),
  ticket_id uuid references public.trouble_tickets(id) on delete set null,
  reported_by uuid references public.profiles(id) on delete set null,
  reported_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger shipment_loss_damage_set_updated_at
before update on public.shipment_loss_damage
for each row execute function public.set_updated_at();

create index shipment_loss_damage_shipment_id_idx
  on public.shipment_loss_damage(shipment_id);
create index shipment_loss_damage_box_id_idx
  on public.shipment_loss_damage(shipment_box_id);
create index shipment_loss_damage_vendor_id_idx
  on public.shipment_loss_damage(shipping_vendor_id);
create index shipment_loss_damage_ticket_id_idx
  on public.shipment_loss_damage(ticket_id);
create index shipment_loss_damage_reported_by_idx
  on public.shipment_loss_damage(reported_by);

-- ===========================================================================
-- 6. shipments — destination snapshot, cost, payment milestone, reshipment
-- ===========================================================================

-- The shipped destination is frozen on the shipment. A later edit to the
-- customer master must not silently rewrite where a shipment went (GEN-030);
-- the snapshot is the historical truth, and the customer-address edit is
-- rejected outright once a shipment exists.
alter table public.shipments
  add column destination_address_id uuid references public.customer_addresses(id) on delete set null,
  add column destination_address_line_1 text,
  add column destination_address_line_2 text,
  add column destination_city text,
  add column destination_state text,
  add column destination_postal_code text,
  add column destination_region_id uuid references public.regions(id) on delete set null,
  add column shipping_cost numeric(12, 2) not null default 0 check (shipping_cost >= 0),
  add column payment_received_at timestamptz,
  add column reshipment_of_shipment_id uuid references public.shipments(id) on delete set null;

create index shipments_destination_address_id_idx
  on public.shipments(destination_address_id);
create index shipments_destination_region_id_idx
  on public.shipments(destination_region_id);
create index shipments_reshipment_of_shipment_id_idx
  on public.shipments(reshipment_of_shipment_id);

-- SHP-007 queries by customer name, destination address or city, so those
-- columns are indexed on the shipment rather than reached through the order.
create index shipments_destination_city_idx
  on public.shipments(destination_city);
create index shipments_shipped_at_idx
  on public.shipments(shipped_at);
create index shipments_estimated_delivery_date_idx
  on public.shipments(estimated_delivery_date);

-- The baseline made tracking_number globally unique. Under the DEC-002
-- org-scoped revision, one organization's carrier tracking number must not
-- stop another organization from using the same one.
alter table public.shipments
  drop constraint shipments_tracking_number_key;
alter table public.shipments
  add constraint shipments_org_id_tracking_number_key unique (org_id, tracking_number);

-- ===========================================================================
-- 7. Retention (SHP-011)
-- ===========================================================================

-- Shipping status information is retained for at least 30 days after the
-- LATER of full delivery and receipt of payment. The requirement sets a
-- minimum retention period, not a duty to delete: the trigger refuses a
-- deletion before the window has passed and permits it afterwards.
--
-- The milestone is the greater of delivered_at and payment_received_at. If
-- either is missing the milestone has not occurred yet, so the row is still
-- held — the audit brief is explicit that an incomplete milestone must not be
-- assumed to have happened.
--
-- payment_received_at is C4-owned for now: ORD-015 (payment dates) belongs to
-- C3, and C3 will populate this column when it records an order payment.
--
-- The guard applies to EVERY delete of a shipment, including the cascade
-- from a deleted order (shipments.order_id is ON DELETE CASCADE). A cascade
-- that erased a shipment inside its retention window would defeat the
-- requirement, so it is refused the same way a direct delete is. Deleting an
-- order whose shipments are still retained therefore fails with ICE01 — the
-- same honest answer as trying to delete the shipment directly.
create function public.guard_shipment_retention()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  v_milestone timestamptz;
begin
  -- OLD, not NEW: NEW is null in a DELETE trigger.
  if old.delivered_at is null or old.payment_received_at is null then
    raise exception 'ICE_RETENTION_HOLD: shipment % has no completed delivery and payment milestone', old.id
      using errcode = 'ICE01';
  end if;

  v_milestone := greatest(old.delivered_at, old.payment_received_at);

  if now() < v_milestone + interval '30 days' then
    raise exception 'ICE_RETENTION_HOLD: shipment % is retained until %', old.id,
      v_milestone + interval '30 days'
      using errcode = 'ICE01';
  end if;

  return old;
end;
$$;

create trigger shipments_guard_retention
before delete on public.shipments
for each row execute function public.guard_shipment_retention();

commit;
