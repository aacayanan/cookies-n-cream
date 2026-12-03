-- Rollback for C6 — User-maintained validation parameters.
-- Reverses backend/db/init/08_20261202_c6_validation_settings.sql. Any values
-- admins changed are lost; the app falls back to the built-in defaults.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/08_20261202_c6_validation_settings.down.sql
begin;

drop table if exists public.validation_settings;

commit;
