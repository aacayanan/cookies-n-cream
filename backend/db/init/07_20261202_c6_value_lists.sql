-- C6 — User-maintained field value lists (GEN-012).
--
-- Ticket: #20 (C6 — Reports, print/preview, export, contextual help, ...)
--
-- Applies on top of 06_20261202_c6_help_content.sql. Rollback:
--   backend/db/down/07_20261202_c6_value_lists.down.sql
--
-- Design (same pattern as help_content):
--   * Default lists ship with the frontend (frontend/src/lib/value-lists.js).
--     This table holds only the lists an organization's admins have
--     replaced, so no rows for a list_key means "use the default".
--   * Scoped per organization; writes are admin-only at the API layer.
--   * A list is replaced whole: the API deletes the org's rows for the key
--     and inserts the new values in one transaction. sort_order keeps the
--     order the admin typed.
begin;

create table public.value_list_items (
  org_id uuid not null references public.organizations(id) on delete cascade,
  -- "<screen>.<field>", e.g. "customer.state".
  list_key text not null
    check (list_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(list_key) <= 100),
  value text not null
    check (btrim(value) <> '' and char_length(value) <= 100),
  sort_order integer not null check (sort_order >= 0),
  updated_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  primary key (org_id, list_key, value)
);

create index value_list_items_org_id_list_key_sort_order_idx
  on public.value_list_items (org_id, list_key, sort_order);

commit;
