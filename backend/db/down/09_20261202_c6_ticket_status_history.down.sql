-- Rollback for C6 — Ticket status history.
-- Reverses backend/db/init/09_20261202_c6_ticket_status_history.sql. The
-- recorded history is lost; tickets themselves are untouched.
--
-- Run with:
--   docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
--     < backend/db/down/09_20261202_c6_ticket_status_history.down.sql
begin;

drop trigger if exists trouble_tickets_record_status on public.trouble_tickets;
drop function if exists public.record_ticket_status();
drop table if exists public.ticket_status_history;

commit;
