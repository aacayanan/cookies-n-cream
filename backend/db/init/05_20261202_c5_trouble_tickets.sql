-- C5: ticket sources, lifecycle fields, and organization-scoped problem guides.
begin;

create table public.ticket_typical_problems (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.organizations(id) on delete cascade,
  name text not null check (btrim(name) <> ''),
  unique (org_id, name)
);

create table public.ticket_recommended_actions (
  id uuid primary key default gen_random_uuid(),
  problem_id uuid not null references public.ticket_typical_problems(id) on delete cascade,
  action text not null check (btrim(action) <> ''),
  unique (problem_id, action)
);

alter table public.trouble_tickets
  add column reporter_kind text not null default 'internal'
    check (reporter_kind in ('internal', 'customer')),
  add column reporter_name text check (btrim(reporter_name) <> ''),
  add column customer_id uuid references public.customers(id) on delete set null,
  add column problem_type text not null default 'General' check (btrim(problem_type) <> ''),
  add column typical_problem_id uuid references public.ticket_typical_problems(id) on delete set null,
  add column reported_on date not null default (now() at time zone 'UTC')::date,
  add column detected_on date,
  add column resolution text,
  add column source_module text not null default 'manual'
    check (source_module in ('manual', 'order_entry', 'inventory', 'shipment_tracking')),
  add column inventory_movement_id uuid unique references public.inventory_movements(id) on delete set null,
  add column shortage_lines jsonb,
  add constraint trouble_tickets_customer_reporter_name
    check (reporter_kind <> 'customer' or reporter_name is not null);

-- Preserve known timestamps and source records for tickets created by C3/C4.
update public.trouble_tickets t
   set reported_on = (t.created_at at time zone 'UTC')::date,
       reporter_name = (select nullif(btrim(p.full_name), '') from public.profiles p where p.id = t.created_by),
       customer_id = (select o.customer_id from public.orders o where o.id = t.order_id and o.org_id = t.org_id);

update public.trouble_tickets t
   set source_module = 'shipment_tracking',
       problem_type = case l.problem_type when 'lost' then 'Lost shipment box' else 'Damaged shipment box' end,
       reported_on = (l.reported_at at time zone 'UTC')::date,
       detected_on = (l.reported_at at time zone 'UTC')::date
  from public.shipment_loss_damage l
 where l.ticket_id = t.id;

update public.trouble_tickets
   set source_module = 'order_entry', problem_type = 'Inventory shortage'
 where source_module = 'manual' and title = 'Shortage on a new order';

create index trouble_tickets_org_reported_idx on public.trouble_tickets (org_id, reported_on);
create index trouble_tickets_customer_id_idx on public.trouble_tickets (customer_id);
create index trouble_tickets_typical_problem_id_idx on public.trouble_tickets (typical_problem_id);

-- Use the movement actor's organization because warehouse stock is global.
create function public.open_inventory_removal_ticket()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  actor_org uuid;
  actor_name text;
  item_label text;
  issue_type text;
begin
  select p.org_id, coalesce(nullif(btrim(p.full_name), ''), u.email)
    into actor_org, actor_name
    from public.profiles p join public.users u on u.id = p.id
   where p.id = new.created_by;

  if not found then
    raise exception 'Defect and spoilage removals require a reporting user' using errcode = '23514';
  end if;

  select name || ' (' || sku || ')' into item_label
    from public.inventory_items where id = new.inventory_item_id;

  issue_type := case new.disposition when 'defective' then 'Inventory defect' else 'Inventory spoilage' end;

  insert into public.trouble_tickets (
    org_id, title, description, created_by, reporter_name, problem_type,
    reported_on, detected_on, source_module, inventory_movement_id
  ) values (
    actor_org, issue_type || ': ' || item_label,
    pg_catalog.concat_ws(E'\n', 'Removed ' || -(new.quantity_delta::bigint) || ' from ' || item_label || '.',
                         nullif(btrim(new.notes), '')),
    new.created_by, actor_name, issue_type,
    (new.created_at at time zone 'UTC')::date, (new.occurred_at at time zone 'UTC')::date,
    'inventory', new.id
  );
  return new;
end;
$$;

create trigger inventory_removal_opens_ticket
after insert on public.inventory_movements
for each row
when (new.movement_type = 'adjustment' and new.quantity_delta < 0 and new.disposition in ('defective', 'spoilage'))
execute function public.open_inventory_removal_ticket();

commit;
