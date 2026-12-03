-- Rollback for 10_20261203_inventory_flavor_images.sql.
--
-- Drops the flavor card image reference added to product_flavors. Idempotent.
begin;

alter table if exists public.product_flavors
  drop column if exists image_key;

commit;
