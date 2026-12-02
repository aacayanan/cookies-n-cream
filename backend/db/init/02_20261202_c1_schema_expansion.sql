-- C1 — Schema expansion: customer status/addresses, product references, inventory model.
--
-- Ticket: docs/audit/issues/C1-schema-foundations.md
-- Covers: ORD-002/003/004, INV-001/002/003/005/006/007/008, GEN-006/013/016.
--
-- Applies on top of the baseline backend/db/init/01_schema.sql. Rollback:
--   backend/db/down/02_20261202_c1_schema_expansion.down.sql
--
-- Conventions followed (see backend/db/init/README.md):
--   * enum type names public.<singular>_<suffix>, values lowercase snake_case
--   * index names <table>_<column>_idx, trigger names <table>_set_updated_at
--   * business tables carry org_id; inventory_items and the new catalogue
--     tables are global (DEC-002 revision: inventory is global supplier data)
--   * actor foreign keys are on delete set null so history survives user
--     deletion; referenced business rows are on delete restrict
--
-- Everything below runs in one transaction: either the whole expansion lands
-- or none of it does.
begin;

-- ===========================================================================
-- 1. Enums
-- ===========================================================================

-- ORD-002: customer status preferred / ok / shaky. Lowercase to match the
-- frontend contract (frontend/src/lib/customer-data.js uses "preferred" |
-- "ok" | "shaky"; frontend/src/lib/format.js maps ok -> "OK" for display).
-- Notebook UT-027 rejects "vip" — the enum enforces it at the storage layer.
create type public.customer_status as enum ('preferred', 'ok', 'shaky');

-- ORD-002: discriminator for the two address kinds a customer holds.
create type public.customer_address_kind as enum ('shipping', 'billing');

-- INV-004/005/006/008: the kind of ledger operation.
create type public.inventory_movement_type as enum (
  'receipt',
  'shipment',
  'adjustment'
);

-- INV-008: the class text's SHIPPED / DEFECTIVE PRODUCT / PRODUCT SPOILAGE,
-- stored lowercase like every other enum in this schema.
create type public.inventory_disposition as enum (
  'shipped',
  'defective',
  'spoilage'
);

-- INV-003 schedule, INV-005 planned-to-actual conversion.
create type public.planned_receipt_status as enum (
  'planned',
  'received',
  'cancelled'
);

-- ===========================================================================
-- 2. Customers: status and distinct shipping / billing addresses
-- ===========================================================================

-- Status defaults to 'ok' rather than the enum's first value: under ORD-012
-- 'preferred' has no order-size limit, so defaulting to it would silently
-- grant unlimited order value, and 'shaky' would penalise every new
-- customer. 'ok' is the neutral middle tier ($3,000 limit).
alter table public.customers
  add column status public.customer_status not null default 'ok';

-- One shipping and one billing address per customer. The kind discriminator
-- keeps the two explicit (ORD-002) and leaves room for more addresses later.
-- No org_id: the table scopes through its parent customer row, exactly like
-- order_items and shipment_events.
create table public.customer_addresses (
  id uuid primary key default gen_random_uuid(),
  customer_id uuid not null references public.customers(id) on delete cascade,
  kind public.customer_address_kind not null,
  address_line_1 text not null check (btrim(address_line_1) <> ''),
  address_line_2 text,
  city text,
  state text,
  postal_code text,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (customer_id, kind)
);

create trigger customer_addresses_set_updated_at
before update on public.customer_addresses
for each row execute function public.set_updated_at();

create index customer_addresses_kind_idx
  on public.customer_addresses(kind);

create index customer_addresses_created_by_idx
  on public.customer_addresses(created_by);

create index customers_status_idx
  on public.customers(status);

-- Carry the existing single address block over as the shipping address. On a
-- fresh checkout there are no customer rows, so this is a no-op; on a
-- populated database it preserves the data instead of dropping it.
insert into public.customer_addresses (
  customer_id, kind, address_line_1, address_line_2, city, state, postal_code
)
select id, 'shipping', address_line_1, address_line_2, city, state, postal_code
  from public.customers
 where address_line_1 is not null;

-- The generic block is now redundant: a customer holds its addresses in
-- customer_addresses, where the shipping/billing distinction is explicit.
alter table public.customers
  drop column address_line_1,
  drop column address_line_2,
  drop column city,
  drop column state,
  drop column postal_code;

-- GEN-013 (hyphenated names) needs no schema change: customers.name is
-- already free text and stores "Mary-Jane Smith-Lee" verbatim (notebook
-- UT-026, "name stored unchanged"). No first/middle/last split is added —
-- splitting would risk mangling hyphenated components — and no restrictive
-- character check is added, since it could reject hyphenated or accented
-- names. The requirement is enforced at the API layer in C2.

-- ===========================================================================
-- 3. Product reference lists (ORD-003/004, INV-001)
-- ===========================================================================

-- Administrator-maintained lists, not hardcoded arrays (ORD-004). Global
-- reference data, like inventory_items — a per-org flavour list would make
-- the global stock table referentially ambiguous.
create table public.product_flavors (
  id uuid primary key default gen_random_uuid(),
  name text not null unique check (btrim(name) <> ''),
  description text,
  sort_order integer not null default 0,
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.container_sizes (
  id uuid primary key default gen_random_uuid(),
  name text not null unique check (btrim(name) <> ''),
  description text,
  sort_order integer not null default 0,
  is_active boolean not null default true,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger product_flavors_set_updated_at
before update on public.product_flavors
for each row execute function public.set_updated_at();

create trigger container_sizes_set_updated_at
before update on public.container_sizes
for each row execute function public.set_updated_at();

create index product_flavors_created_by_idx
  on public.product_flavors(created_by);

create index container_sizes_created_by_idx
  on public.container_sizes(created_by);

-- Products are tracked by flavour and package size (INV-001). No cases,
-- unit-conversion or price-basis column is added here: DEC-006 (how cases
-- relate to container sizes and stored stock units, what the price basis is,
-- what the rounding rules are) is still open, and adding those columns would
-- cement an undecided design.
alter table public.inventory_items
  add column flavor_id uuid references public.product_flavors(id) on delete restrict,
  add column container_size_id uuid references public.container_sizes(id) on delete restrict;

-- Backfill legacy items before the columns become mandatory. No-op on an
-- empty inventory_items table.
do $$
begin
  if exists (select 1 from public.inventory_items where flavor_id is null) then
    insert into public.product_flavors (name)
    values ('Unspecified flavor')
    on conflict (name) do nothing;

    update public.inventory_items
       set flavor_id = (
         select id from public.product_flavors where name = 'Unspecified flavor'
       )
     where flavor_id is null;
  end if;

  if exists (select 1 from public.inventory_items where container_size_id is null) then
    insert into public.container_sizes (name)
    values ('Unspecified size')
    on conflict (name) do nothing;

    update public.inventory_items
       set container_size_id = (
         select id from public.container_sizes where name = 'Unspecified size'
       )
     where container_size_id is null;
  end if;
end $$;

alter table public.inventory_items
  alter column flavor_id set not null,
  alter column container_size_id set not null;

create index inventory_items_flavor_id_idx
  on public.inventory_items(flavor_id);

create index inventory_items_container_size_id_idx
  on public.inventory_items(container_size_id);

-- ===========================================================================
-- 4. Inventory: available vs committed stock (INV-002)
-- ===========================================================================

-- Stock present but committed to unfilled orders. A counter rather than a
-- derived sum, because C3's atomic reservation needs a lockable single-row
-- predicate:
--
--   update inventory_items
--      set quantity_committed = quantity_committed + :n
--    where id = :id and quantity_on_hand - quantity_committed >= :n
--
-- Postgres re-evaluates that predicate after taking the row lock, so two
-- concurrent reservations of 7 from 10 available cannot both succeed.
alter table public.inventory_items
  add column quantity_committed integer not null default 0
    check (quantity_committed >= 0);

-- Committed stock can never exceed physical stock, which keeps available
-- stock non-negative. Relaxing this for backorders is DEC-008, deliberately
-- left undecided.
alter table public.inventory_items
  add constraint inventory_items_committed_lte_on_hand_check
    check (quantity_committed <= quantity_on_hand);

-- Available stock is derived, so it can never drift from the two counters.
-- Mirrors the existing generated column on order_items.line_total.
alter table public.inventory_items
  add column quantity_available integer
    generated always as (quantity_on_hand - quantity_committed) stored;

-- ===========================================================================
-- 5. Inventory: catalogue retirement (INV-006, GEN-006)
-- ===========================================================================

-- Two different things are called "removal" and both must preserve history:
--
--   * removing stock (defect / spoilage / count correction) is an
--     inventory_movements row with a negative delta, written in section 7;
--   * retiring a product from the catalogue is is_active = false, labelled
--     with who did it and when.
--
-- The row itself is never hard-deleted once it has history: the movement
-- ledger's foreign key is on delete restrict, as is order_items'.
alter table public.inventory_items
  add column deactivated_at timestamptz,
  add column deactivated_by uuid references public.profiles(id) on delete set null;

-- A recorded deactivation must belong to an inactive item. The constraint
-- runs in this direction rather than the other way round so that rolling
-- back and re-applying the migration works: the baseline schema allows an
-- item to be inactive without recording when it was retired, and the
-- rollback drops these columns entirely.
alter table public.inventory_items
  add constraint inventory_items_deactivated_implies_inactive_check
    check (deactivated_at is null or not is_active);

-- ===========================================================================
-- 6. Planned receipts (INV-003, INV-005)
-- ===========================================================================

create table public.planned_receipts (
  id uuid primary key default gen_random_uuid(),
  inventory_item_id uuid not null references public.inventory_items(id) on delete restrict,
  expected_date date not null,
  expected_quantity integer not null check (expected_quantity > 0),
  received_quantity integer,
  status public.planned_receipt_status not null default 'planned',
  received_at timestamptz,
  notes text,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (
    (status = 'planned' and received_at is null and received_quantity is null)
    or (status = 'received' and received_at is not null and received_quantity > 0)
    or (status = 'cancelled' and received_at is null and received_quantity is null)
  )
);

create trigger planned_receipts_set_updated_at
before update on public.planned_receipts
for each row execute function public.set_updated_at();

create index planned_receipts_inventory_item_id_idx
  on public.planned_receipts(inventory_item_id);

create index planned_receipts_expected_date_idx
  on public.planned_receipts(expected_date);

create index planned_receipts_status_idx
  on public.planned_receipts(status);

create index planned_receipts_created_by_idx
  on public.planned_receipts(created_by);

-- ===========================================================================
-- 7. Inventory movement ledger (INV-006/007/008, GEN-006)
-- ===========================================================================

-- Append-only history of every inventory change, modelled on the existing
-- shipment_events pattern: actor foreign key, business timestamp, no
-- updated_at and no update trigger.
--
-- movement_type says what the operation was; disposition says why the stock
-- left. There is no redundancy — disposition is null only for receipts and
-- for plain count adjustments.
create table public.inventory_movements (
  id uuid primary key default gen_random_uuid(),
  inventory_item_id uuid not null references public.inventory_items(id) on delete restrict,
  movement_type public.inventory_movement_type not null,
  quantity_delta integer not null check (quantity_delta <> 0),
  disposition public.inventory_disposition,
  order_id uuid references public.orders(id) on delete restrict,
  planned_receipt_id uuid references public.planned_receipts(id) on delete set null,
  notes text,
  occurred_at timestamptz not null default now(),
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  check (
    (
      movement_type = 'receipt'
      and quantity_delta > 0
      and disposition is null
    )
    or (
      movement_type = 'shipment'
      and quantity_delta < 0
      and disposition = 'shipped'
      and order_id is not null
    )
    or (
      movement_type = 'adjustment'
      and quantity_delta <> 0
      and (disposition is null or disposition in ('defective', 'spoilage'))
    )
  )
);

create index inventory_movements_item_time_idx
  on public.inventory_movements(inventory_item_id, occurred_at desc);

create index inventory_movements_order_id_idx
  on public.inventory_movements(order_id);

create index inventory_movements_type_time_idx
  on public.inventory_movements(movement_type, occurred_at desc);

create index inventory_movements_planned_receipt_id_idx
  on public.inventory_movements(planned_receipt_id);

create index inventory_movements_created_by_idx
  on public.inventory_movements(created_by);

-- ===========================================================================
-- 8. Sanctioned write path
-- ===========================================================================

-- Every quantity change goes through apply_inventory_movement(), so a change
-- cannot happen without a ledger row carrying actor and time (INV-007,
-- GEN-006). Never UPDATE inventory_items.quantity_on_hand directly.
--
-- The functions are deliberately thin: the Python side calls them from
-- db.transaction(). They are the one place in the schema that knows the sign
-- convention.
create function public.apply_inventory_movement(
  p_inventory_item_id uuid,
  p_movement_type public.inventory_movement_type,
  p_quantity_delta integer,
  p_disposition public.inventory_disposition default null,
  p_actor_id uuid default null,
  p_order_id uuid default null,
  p_planned_receipt_id uuid default null,
  p_notes text default null
)
returns public.inventory_movements
language plpgsql
set search_path = ''
as $$
declare
  v_item public.inventory_items%rowtype;
  v_movement public.inventory_movements%rowtype;
begin
  if p_movement_type is null then
    raise exception 'movement type is required' using errcode = '22023';
  end if;

  if p_quantity_delta is null or p_quantity_delta = 0 then
    raise exception 'movement quantity must be non-zero' using errcode = '22023';
  end if;

  if p_movement_type = 'receipt' then
    if p_quantity_delta <= 0 then
      raise exception 'receipt movements must increase stock' using errcode = '22023';
    end if;
    if p_disposition is not null then
      raise exception 'receipt movements cannot carry a disposition' using errcode = '22023';
    end if;
  elsif p_movement_type = 'shipment' then
    if p_quantity_delta >= 0 then
      raise exception 'shipment movements must reduce stock' using errcode = '22023';
    end if;
    if p_disposition is distinct from 'shipped' then
      raise exception 'shipment movements must be dispositioned as shipped' using errcode = '22023';
    end if;
    if p_order_id is null then
      raise exception 'shipment movements require an order' using errcode = '22023';
    end if;
  else
    if p_disposition = 'shipped' then
      raise exception 'shipped is only valid on a shipment movement' using errcode = '22023';
    end if;
  end if;

  -- Lock the item row so concurrent movements on the same item serialise.
  select * into v_item
    from public.inventory_items
   where id = p_inventory_item_id
     for update;

  if not found then
    raise exception 'inventory item % not found', p_inventory_item_id using errcode = 'P0002';
  end if;

  if v_item.quantity_on_hand + p_quantity_delta < 0 then
    raise exception 'movement would take inventory item % below zero', p_inventory_item_id
      using errcode = '23514';
  end if;

  update public.inventory_items
     set quantity_on_hand = quantity_on_hand + p_quantity_delta
   where id = p_inventory_item_id;

  insert into public.inventory_movements (
    inventory_item_id,
    movement_type,
    quantity_delta,
    disposition,
    order_id,
    planned_receipt_id,
    notes,
    occurred_at,
    created_by,
    created_at
  )
  values (
    p_inventory_item_id,
    p_movement_type,
    p_quantity_delta,
    p_disposition,
    p_order_id,
    p_planned_receipt_id,
    p_notes,
    now(),
    p_actor_id,
    now()
  )
  returning * into v_movement;

  return v_movement;
end;
$$;

-- INV-005: convert a planned receipt into actual stock. One transaction:
-- the item counter moves, the ledger row is written, and the receipt flips to
-- 'received'. A receipt that is already received cannot be converted again,
-- so a double submit cannot duplicate stock.
create function public.receive_planned_receipt(
  p_receipt_id uuid,
  p_received_quantity integer,
  p_actor_id uuid default null,
  p_notes text default null
)
returns public.inventory_movements
language plpgsql
set search_path = ''
as $$
declare
  v_receipt public.planned_receipts%rowtype;
  v_movement public.inventory_movements%rowtype;
begin
  if p_received_quantity is null or p_received_quantity <= 0 then
    raise exception 'received quantity must be positive' using errcode = '22023';
  end if;

  select * into v_receipt
    from public.planned_receipts
   where id = p_receipt_id
     for update;

  if not found then
    raise exception 'planned receipt % not found', p_receipt_id using errcode = 'P0002';
  end if;

  if v_receipt.status <> 'planned' then
    raise exception 'planned receipt % is % and cannot be received',
      p_receipt_id, v_receipt.status using errcode = '23514';
  end if;

  v_movement := public.apply_inventory_movement(
    v_receipt.inventory_item_id,
    'receipt',
    p_received_quantity,
    null,
    p_actor_id,
    null,
    v_receipt.id,
    coalesce(p_notes, 'planned receipt ' || v_receipt.id::text)
  );

  update public.planned_receipts
     set status = 'received',
         received_at = now(),
         received_quantity = p_received_quantity,
         updated_at = now()
   where id = p_receipt_id;

  return v_movement;
end;
$$;

commit;
