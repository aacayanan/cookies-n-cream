-- Inventory flavor cards: the image shown on each flavor card.
--
-- Ticket: inventory cards section.
--
-- Applies on top of 09_20261202_c6_ticket_status_history.sql. Rollback:
--   backend/db/down/10_20261203_inventory_flavor_images.down.sql
--
-- Design: image_key stores the filename under
-- frontend/src/assets/inventory-pictures/ (the Vite asset bundle resolves it
-- at build time). The database stays authoritative about which image a flavor
-- uses; a null or unknown key renders a placeholder rather than a broken img.
begin;

alter table public.product_flavors
  add column image_key text
    check (image_key is null or btrim(image_key) <> '');

comment on column public.product_flavors.image_key is
  'Filename under frontend/src/assets/inventory-pictures/; null renders a placeholder.';

commit;
