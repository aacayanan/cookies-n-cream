-- Rollback for C6 — Editable contextual help.
-- Reverses backend/db/init/03_20261202_c6_help_content.sql. Any help text
-- admins wrote is lost; the app falls back to the built-in defaults.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/03_20261202_c6_help_content.down.sql
begin;

drop table if exists public.help_content;

commit;
