-- Keeps ticket rows and their baseline fields. C5 metadata and guide content are dropped.
begin;

drop trigger if exists inventory_removal_opens_ticket on public.inventory_movements;
drop function if exists public.open_inventory_removal_ticket();

alter table public.trouble_tickets
  drop constraint if exists trouble_tickets_customer_reporter_name,
  drop column if exists shortage_lines,
  drop column if exists inventory_movement_id,
  drop column if exists source_module,
  drop column if exists resolution,
  drop column if exists detected_on,
  drop column if exists reported_on,
  drop column if exists typical_problem_id,
  drop column if exists problem_type,
  drop column if exists customer_id,
  drop column if exists reporter_name,
  drop column if exists reporter_kind;

drop table if exists public.ticket_recommended_actions;
drop table if exists public.ticket_typical_problems;

commit;
