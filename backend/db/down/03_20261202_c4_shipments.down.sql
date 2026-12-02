-- Rollback for C4 — Shipment tracking.
-- Reverses backend/db/init/03_20261202_c4_shipments.sql and restores the C1
-- shape of the schema.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/03_20261202_c4_shipments.down.sql
--
-- Everything below runs in one transaction and is idempotent (if exists
-- throughout).
begin;

-- ===========================================================================
-- 1. The retention trigger and its function first — they sit on shipments.
-- ===========================================================================

drop trigger if exists shipments_guard_retention on public.shipments;
drop function if exists public.guard_shipment_retention();

-- ===========================================================================
-- 2. Child tables, then the tables they point at.
-- ===========================================================================

drop table if exists public.shipment_loss_damage;
drop table if exists public.shipment_box_items;
drop table if exists public.shipment_boxes;
drop table if exists public.shipping_rates;
drop table if exists public.shipping_vendors;
drop table if exists public.shipping_methods;

-- ===========================================================================
-- 3. shipments back to its C1 shape.
-- ===========================================================================

-- The two indexes on columns that already existed (shipped_at and
-- estimated_delivery_date) do not go with a dropped column, so they are
-- dropped explicitly. The ones on the added columns follow the columns.
drop index if exists public.shipments_shipped_at_idx;
drop index if exists public.shipments_estimated_delivery_date_idx;

-- The org-scoped tracking-number constraint goes before the global one comes
-- back, so the two never overlap.
alter table public.shipments
  drop constraint if exists shipments_org_id_tracking_number_key;

-- Postgres has no "add constraint if not exists", so the global unique goes
-- back only when it is not already there — that keeps the rollback re-runnable.
do $$
begin
  if not exists (
    select 1
      from pg_constraint
     where conrelid = 'public.shipments'::regclass
       and conname = 'shipments_tracking_number_key'
  ) then
    alter table public.shipments
      add constraint shipments_tracking_number_key unique (tracking_number);
  end if;
end $$;

alter table public.shipments
  drop column if exists reshipment_of_shipment_id,
  drop column if exists payment_received_at,
  drop column if exists shipping_cost,
  drop column if exists destination_region_id,
  drop column if exists destination_postal_code,
  drop column if exists destination_state,
  drop column if exists destination_city,
  drop column if exists destination_address_line_2,
  drop column if exists destination_address_line_1,
  drop column if exists destination_address_id;

-- ===========================================================================
-- 4. customer_addresses back to its C1 shape.
-- ===========================================================================

alter table public.customer_addresses drop column if exists region_id;

-- ===========================================================================
-- 5. The region list, then the enums — nothing references them any more.
-- ===========================================================================

drop table if exists public.regions;

drop type if exists public.shipment_loss_damage_type;
drop type if exists public.vendor_rating;

commit;
