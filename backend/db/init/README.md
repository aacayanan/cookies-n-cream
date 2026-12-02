# Database migrations

The schema lives in SQL files under this directory. There is no migration
runner and no version table — the Postgres container applies the files itself.

## Layout

```
backend/db/init/01_schema.sql                             the baseline
backend/db/init/02_20261202_c1_schema_expansion.sql        a forward migration
backend/db/down/02_20261202_c1_schema_expansion.down.sql   its rollback
```

- **`01_schema.sql` is the baseline.** Later tickets do not edit it. It stays
  the "existing migration" that every new migration has to apply cleanly on top
  of.
- **Forward migrations** are named `<NN>_<YYYYMMDD>_<slug>.sql` and live in
  `backend/db/init/`. The numeric prefix makes the order explicit and stable —
  the Postgres image runs the files in lexicographic order.
- **Rollbacks** are named after their forward migration and live in
  `backend/db/down/`. They are deliberately *outside* `backend/db/init/`: the
  image executes **every top-level `*.sql`** it finds in the init directory,
  so a rollback sitting there would be run automatically on every fresh
  volume. `backend/db/down/` is not mounted into the container and is only
  ever applied by hand.

## Applying a migration

The `docker-entrypoint-initdb.d` hook fires **only when the data directory is
empty**, so a developer with an existing volume has to apply the file
explicitly:

```bash
docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
  < backend/db/init/02_20261202_c1_schema_expansion.sql
```

`-f -` reads the script from stdin, so no `psql` on the host is needed. Every
forward migration is wrapped in `begin; … commit;` — with `ON_ERROR_STOP=1`
the first error aborts the script and the transaction rolls back whole.

With `psql` on the host, apply everything in order:

```bash
for f in backend/db/init/*.sql; do psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"; done
```

## Rolling back

```bash
docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
  < backend/db/down/02_20261202_c1_schema_expansion.down.sql
```

Rollbacks are written to restore the previous shape exactly, including moving
data back across a table split. They are idempotent (`if exists` throughout).

## Resetting the dev database

```bash
docker compose down -v
docker compose up -d db          # reapplies every migration from scratch
docker compose exec backend python db/seed_dev.py
```

## Verifying the schema

```bash
bash backend/db/verify/verify_c1_schema.sh
```

The harness applies the baseline and the migration to a scratch database
inside the `db` container, runs the acceptance assertions, applies the
rollback, checks the baseline came back, then re-applies the migration and
runs the assertions again. It never touches the development database.

The same checks are available to pytest, but only when a throwaway database
is pointed at:

```bash
docker compose exec -T db createdb -U ice_track ice_track_c1_test
cd backend
TEST_DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track_c1_test \
  python -m pytest tests/test_c1_schema.py -v
```

Without `TEST_DATABASE_URL` that module is skipped, so the rest of the suite
stays fully offline.

## Rules the schema now depends on

### Never write `quantity_on_hand` directly

`inventory_items.quantity_on_hand` is only ever changed by
`public.apply_inventory_movement()`, which adjusts the counter and appends the
matching `inventory_movements` row in one transaction. Writing the column
directly leaves the ledger and the counter disagreeing, and loses the actor
and the timestamp that INV-007 and GEN-006 require.

An opening balance is a receipt movement, not a direct write:

```sql
select public.apply_inventory_movement(
  '<item id>', 'receipt', 10, null, '<actor id>', null, null, 'opening balance'
);
```

### Movement sign convention

| `movement_type` | `quantity_delta` | `disposition` | `order_id` |
|---|---|---|---|
| `receipt` | positive | null | null |
| `shipment` | negative | `shipped` | required |
| `adjustment` | either | null, `defective` or `spoilage` | null |

`movement_type` says what the operation was; `disposition` says why the stock
left. A count change that no shipment explains — a defect or a spoilage — is
an `adjustment` with the matching disposition.

### The global tables

`inventory_items`, `product_flavors`, `container_sizes`, `planned_receipts`
and `inventory_movements` are **global**: they hold the supplier's stock pool,
not one organization's records. This follows the DEC-002 revision — inventory
is global supplier data, every authenticated user can read it, and any
organization's admin may write it.

`inventory_movements.order_id` deliberately crosses that boundary: a global
movement may name one organization's order. The API layer is responsible for
scoping — a member sees only movements with no order, or whose order belongs
to the caller's organization. Admins see everything.

`customer_addresses` carries no `org_id` either, but it is not global: it
scopes through its parent `customers` row, like `order_items` and
`shipment_events`.
