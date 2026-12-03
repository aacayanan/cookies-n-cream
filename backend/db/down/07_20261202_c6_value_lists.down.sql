-- Rollback for C6 — User-maintained field value lists.
-- Reverses backend/db/init/07_20261202_c6_value_lists.sql. Any lists admins
-- edited are lost; the app falls back to the built-in defaults.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/07_20261202_c6_value_lists.down.sql
begin;

drop table if exists public.value_list_items;

commit;
