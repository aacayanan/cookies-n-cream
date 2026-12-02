-- Rollback for C1 — Schema expansion.
-- Reverses backend/db/init/02_20261202_c1_schema_expansion.sql and restores
-- the baseline shape of backend/db/init/01_schema.sql.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/02_20261202_c1_schema_expansion.down.sql
--
-- Everything below runs in one transaction and is idempotent (if exists
-- throughout).
begin;

-- ===========================================================================
-- 1. Functions first — they depend on the row types of the tables below.
-- ===========================================================================

drop function if exists public.receive_planned_receipt(uuid, integer, uuid, text);
drop function if exists public.apply_inventory_movement(
  uuid, public.inventory_movement_type, integer, public.inventory_disposition,
  uuid, uuid, uuid, text
);

-- ===========================================================================
-- 2. Ledger, then the table it points at.
-- ===========================================================================

drop table if exists public.inventory_movements;
drop table if exists public.planned_receipts;

-- ===========================================================================
-- 3. inventory_items back to its baseline shape.
-- ===========================================================================

alter table public.inventory_items
  drop constraint if exists inventory_items_deactivated_implies_inactive_check;
alter table public.inventory_items
  drop constraint if exists inventory_items_committed_lte_on_hand_check;

-- quantity_available is generated from the other two, so it goes first.
alter table public.inventory_items drop column if exists quantity_available;
alter table public.inventory_items drop column if exists quantity_committed;
alter table public.inventory_items drop column if exists deactivated_at;
alter table public.inventory_items drop column if exists deactivated_by;
alter table public.inventory_items drop column if exists flavor_id;
alter table public.inventory_items drop column if exists container_size_id;

-- ===========================================================================
-- 4. Product reference tables — after the inventory_items foreign keys that
--    pointed at them are gone.
-- ===========================================================================

drop table if exists public.product_flavors;
drop table if exists public.container_sizes;

-- ===========================================================================
-- 5. customers back to its baseline shape.
-- ===========================================================================

-- Restore the generic single address block and carry the shipping address
-- back into it, so no address data is lost by the rollback.
alter table public.customers add column address_line_1 text;
alter table public.customers add column address_line_2 text;
alter table public.customers add column city text;
alter table public.customers add column state text;
alter table public.customers add column postal_code text;

update public.customers c
   set address_line_1 = a.address_line_1,
       address_line_2 = a.address_line_2,
       city = a.city,
       state = a.state,
       postal_code = a.postal_code
  from public.customer_addresses a
 where a.customer_id = c.id
   and a.kind = 'shipping';

drop table if exists public.customer_addresses;

alter table public.customers drop column if exists status;

-- ===========================================================================
-- 6. Enums last — nothing references them any more.
-- ===========================================================================

drop type if exists public.planned_receipt_status;
drop type if exists public.inventory_disposition;
drop type if exists public.inventory_movement_type;
drop type if exists public.customer_address_kind;
drop type if exists public.customer_status;

commit;
