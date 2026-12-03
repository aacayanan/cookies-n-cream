-- C3 — Order entry: dates, shipping type, server-computed totals, payments and
-- inventory reservations.
--
-- Ticket: docs/audit/issues/C3-orders-module.md
-- Covers: ORD-003/005/006/008/009/010/012/015, GEN-028/031/032.
--
-- Applies on top of backend/db/init/03_20261202_c4_shipments.sql. Rollback:
--   backend/db/down/04_20261202_c3_orders.down.sql
--
-- Conventions followed (see backend/db/init/README.md):
--   * enum type names public.<singular>_<suffix>, values lowercase snake_case
--   * index names <table>_<column>_idx, trigger names <table>_set_updated_at
--   * business tables carry org_id; child tables scope through their parent FK
--   * forward migrations are one transaction
--
-- What this migration does NOT do: it does not edit 03_20261202_c4_shipments.sql,
-- does not add a second order-status transition table (shipment transitions
-- stay in backend/shipment_logic.py), and does not store full-vs-partial
-- fulfillment — that is derived from shipment_box_items.quantity (DEC-021).
begin;

-- ===========================================================================
-- 1. Orders: display dates, shipping type, totals and the payment milestone
-- ===========================================================================

-- ORD-005: the order form shows the requested shipping type, the desired
-- receipt date and the expected ship date. The concrete shipping method and
-- carrier stay per box on the shipment (DEC-021), so the order records only
-- the requested type as free text.
--
-- ORD-006: subtotal is the sum of the line totals; total is subtotal plus the
-- shipping incurred so far. Both are server-computed — a client-supplied total
-- is never trusted. shipping_cost starts at 0 and becomes the sum of
-- shipments.shipping_cost once C4 has created a shipment; billed_shipping_amount
-- records what ORD-014 has already charged, and shipping_adjustment_amount the
-- difference (positive = charge due, negative = refund/credit due).
--
-- ORD-015: payment_received_at is the latest recorded payment. It mirrors
-- order_payments (section 3) and is also pushed to shipments.payment_received_at
-- so C4's retention trigger can age a shipment out.
alter table public.orders
  add column requested_shipping_type text,
  add column requested_receipt_date date,
  add column expected_ship_date date,
  add column subtotal_amount numeric(12, 2) not null default 0
    check (subtotal_amount >= 0),
  add column shipping_cost numeric(12, 2) not null default 0
    check (shipping_cost >= 0),
  add column billed_shipping_amount numeric(12, 2) not null default 0
    check (billed_shipping_amount >= 0),
  add column shipping_adjustment_amount numeric(12, 2) not null default 0,
  add column total_amount numeric(12, 2) not null default 0
    check (total_amount >= 0),
  add column payment_received_at timestamptz;

create index orders_payment_received_at_idx
  on public.orders(payment_received_at);

-- ===========================================================================
-- 2. Inventory reservations (ORD-010)
-- ===========================================================================

-- A reservation is the order's claim on stock, distinct from shipment
-- consumption. inventory_items.quantity_committed remains the atomic, lockable
-- counter (see the C1 comment) — the conditional UPDATE re-evaluates
-- `quantity_on_hand - quantity_committed >= :n` after taking the row lock, so
-- two concurrent reservations cannot both consume the same available stock.
--
-- This table is the auditable per-line record: it says which order line holds
-- how much, how much has been consumed by shipment, and whether the remainder
-- was released by cancellation. DEC-018 deferred this table to C3.
create type public.reservation_status as enum ('active', 'released', 'consumed');

create table public.inventory_reservations (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references public.orders(id) on delete cascade,
  order_item_id uuid not null references public.order_items(id) on delete cascade,
  inventory_item_id uuid not null references public.inventory_items(id) on delete restrict,
  -- The quantity the order line reserved when it was created.
  quantity integer not null check (quantity > 0),
  -- How much of that reservation a shipment has consumed so far. A partial
  -- shipment increases this; the unshipped balance stays reserved.
  consumed_quantity integer not null default 0
    check (consumed_quantity >= 0 and consumed_quantity <= quantity),
  status public.reservation_status not null default 'active',
  released_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- One reservation per order line; order_items already makes a line unique
  -- per inventory item within its order.
  unique (order_item_id),
  check (
    (status = 'active' and released_at is null)
    or (status = 'released' and released_at is not null)
    or (status = 'consumed' and released_at is null and consumed_quantity = quantity)
  )
);

create trigger inventory_reservations_set_updated_at
before update on public.inventory_reservations
for each row execute function public.set_updated_at();

create index inventory_reservations_order_id_idx
  on public.inventory_reservations(order_id);

create index inventory_reservations_inventory_item_id_idx
  on public.inventory_reservations(inventory_item_id);

create index inventory_reservations_status_idx
  on public.inventory_reservations(status);

-- ===========================================================================
-- 3. Order payments (ORD-015)
-- ===========================================================================

-- ORD-015 asks for "the date or dates on which payment was received" — a list,
-- not a single field. Each row is one recorded payment. DEC-009 (due dates,
-- allocations, partial-payment balances) is still open, so this records the
-- date and amount without inventing accounting rules; ORD-016's amount-due
-- report can derive `total_amount - sum(amount)` later.
create table public.order_payments (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references public.orders(id) on delete cascade,
  amount numeric(12, 2) not null check (amount >= 0),
  received_on date not null,
  notes text,
  recorded_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now()
);

create index order_payments_order_id_idx
  on public.order_payments(order_id);

create index order_payments_received_on_idx
  on public.order_payments(received_on);

create index order_payments_recorded_by_idx
  on public.order_payments(recorded_by);

commit;
