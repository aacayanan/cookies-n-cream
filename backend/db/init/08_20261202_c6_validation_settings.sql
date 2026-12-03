-- C6 — User-maintained validation parameters (GEN-011).
--
-- Ticket: #20 (C6 — Reports, print/preview, export, contextual help, ...)
--
-- Applies on top of 07_20261202_c6_value_lists.sql. Rollback:
--   backend/db/down/08_20261202_c6_validation_settings.down.sql
--
-- Design (same pattern as help_content and value_list_items):
--   * The settings and their defaults are defined in backend/app.py
--     (VALIDATION_SETTINGS): the per-status order limits (ORD-012) and the
--     invoice payment terms used by the outstanding-invoices report (ORD-016).
--     This table holds only the values an organization's admins changed, so
--     an empty table means "use the defaults" and no seed data is needed.
--   * Scoped per organization; writes are admin-only at the API layer, which
--     also checks each value against the setting's allowed range.
begin;

create table public.validation_settings (
  org_id uuid not null references public.organizations(id) on delete cascade,
  -- e.g. "order_limit.ok", "invoice.terms_days".
  setting_key text not null
    check (setting_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(setting_key) <= 100),
  value numeric(14, 2) not null check (value >= 0),
  updated_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (org_id, setting_key)
);

create trigger validation_settings_set_updated_at
before update on public.validation_settings
for each row execute function public.set_updated_at();

commit;
