-- C6 — Editable contextual help (GEN-019/020, part of GEN-021/022).
--
-- Ticket: #20 (C6 — Reports, print/preview, export, contextual help, ...)
--
-- Applies on top of 02_20261202_c1_schema_expansion.sql. Rollback:
--   backend/db/down/03_20261202_c6_help_content.down.sql
--
-- Design:
--   * The default help text ships with the frontend
--     (frontend/src/lib/help-content.js). This table holds only the
--     overrides an organization's admins have written, so an empty table
--     means "use the defaults" and no seed data is needed.
--   * Scoped per organization like every other business table: one org's
--     admin cannot change the help another org sees.
--   * Only the text is editable. Whether a field is mandatory is a fact of
--     the validation rules, not of the help, so it stays in the code.
--   * Writes are restricted to admins at the API layer (require_role).
begin;

create table public.help_content (
  org_id uuid not null references public.organizations(id) on delete cascade,
  -- "<screen>.<field>" for field help, "<screen>" for screen help,
  -- e.g. "customer.name" or "customers".
  help_key text not null
    check (help_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(help_key) <= 100),
  body text not null
    check (btrim(body) <> '' and char_length(body) <= 2000),
  updated_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (org_id, help_key)
);

create trigger help_content_set_updated_at
before update on public.help_content
for each row execute function public.set_updated_at();

commit;
