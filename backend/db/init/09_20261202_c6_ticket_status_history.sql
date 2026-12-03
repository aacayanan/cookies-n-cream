-- C6 — Ticket status history (TKT-012).
--
-- Ticket: #20 (C6 — Reports, print/preview, export, contextual help, ...)
--
-- Applies on top of 08_20261202_c6_validation_settings.sql. Rollback:
--   backend/db/down/09_20261202_c6_ticket_status_history.down.sql
--
-- TKT-012 asks for the average number of tickets open and being worked per
-- day. trouble_tickets only keeps the current status, so this table records
-- every status a ticket has had and when it got it. The daily counts are
-- reconstructed from it (backend/app.py, build_daily_ticket_counts).
--
-- Design:
--   * Rows are written by triggers on trouble_tickets, so every way a ticket
--     is created or changed (manual entry, order/inventory/shipment
--     generated tickets, the C5 lifecycle API) is recorded without touching
--     the C5 code.
--   * Times follow the business dates: a ticket counts as open from its
--     reported date (start of day, UTC), and closing uses the resolved date
--     an admin entered (C5 lets it be backdated). A change is never
--     recorded before the ticket's previous change, so the order stays right.
--   * Backfill: tickets that existed before this migration get an "open"
--     row at their reported date, and a row for their current status. A
--     closed ticket's row uses resolved_at; an in-progress ticket's uses
--     updated_at, the best timestamp available. History is exact from here on.
begin;

create table public.ticket_status_history (
  id bigint generated always as identity primary key,
  ticket_id uuid not null references public.trouble_tickets(id) on delete cascade,
  org_id uuid not null references public.organizations(id) on delete cascade,
  from_status public.ticket_status,
  to_status public.ticket_status not null,
  changed_at timestamptz not null default now()
);

create index ticket_status_history_org_id_changed_at_idx
  on public.ticket_status_history (org_id, changed_at);

create index ticket_status_history_ticket_id_idx
  on public.ticket_status_history (ticket_id);

create function public.record_ticket_status()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  changed timestamptz;
  previous timestamptz;
begin
  if tg_op = 'INSERT' then
    insert into public.ticket_status_history (ticket_id, org_id, from_status, to_status, changed_at)
    values (new.id, new.org_id, null, new.status, new.reported_on::timestamp at time zone 'UTC');
    return new;
  end if;

  if new.status is not distinct from old.status then
    return new;
  end if;

  changed := case
    when new.status in ('resolved', 'closed') and new.resolved_at is not null
      then new.resolved_at
    else now()
  end;
  select max(h.changed_at) into previous
    from public.ticket_status_history h
   where h.ticket_id = new.id;
  if previous is not null and changed < previous then
    changed := previous;
  end if;

  insert into public.ticket_status_history (ticket_id, org_id, from_status, to_status, changed_at)
  values (new.id, new.org_id, old.status, new.status, changed);
  return new;
end;
$$;

create trigger trouble_tickets_record_status
after insert or update of status on public.trouble_tickets
for each row execute function public.record_ticket_status();

-- Backfill tickets created before this migration.
insert into public.ticket_status_history (ticket_id, org_id, from_status, to_status, changed_at)
select t.id, t.org_id, null, 'open', t.reported_on::timestamp at time zone 'UTC'
from public.trouble_tickets t;

insert into public.ticket_status_history (ticket_id, org_id, from_status, to_status, changed_at)
select t.id, t.org_id, 'open', t.status,
       greatest(
         t.reported_on::timestamp at time zone 'UTC',
         case when t.status in ('resolved', 'closed')
              then coalesce(t.resolved_at, t.updated_at)
              else t.updated_at end
       )
from public.trouble_tickets t
where t.status <> 'open';

commit;
