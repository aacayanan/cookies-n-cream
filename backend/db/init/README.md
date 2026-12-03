# Database migrations

The schema lives in SQL files under this directory. There is no migration
runner and no version table — the Postgres container applies the files itself.

## Layout

```
backend/db/init/01_schema.sql                             the baseline
backend/db/init/02_20261202_c1_schema_expansion.sql        a forward migration
backend/db/down/02_20261202_c1_schema_expansion.down.sql   its rollback
backend/db/init/03_20261202_c4_shipments.sql               a forward migration
backend/db/down/03_20261202_c4_shipments.down.sql          its rollback
backend/db/init/04_20261202_c3_orders.sql                  a forward migration
backend/db/down/04_20261202_c3_orders.down.sql             its rollback
backend/db/init/05_20261202_c5_trouble_tickets.sql         a forward migration
backend/db/down/05_20261202_c5_trouble_tickets.down.sql    its rollback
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

For a presentation-ready database, one command drops and recreates the schema,
applies every migration above, and loads the six-month demo dataset (see
[DEMO.md](../../../DEMO.md)):

```bash
make demo
```

The same reset with the small development seed instead:

```bash
docker compose down -v
docker compose up -d db          # reapplies every migration from scratch
docker compose exec backend python db/seed_dev.py
```

## Verifying the schema

```bash
bash backend/db/verify/verify_c1_schema.sh
bash backend/db/verify/verify_c4_schema.sh
bash backend/db/verify/verify_c3_schema.sh
```

The harness applies the baseline and the migration to a scratch database
inside the `db` container, runs the acceptance assertions, applies the
rollback, checks the baseline came back, then re-applies the migration and
runs the assertions again. It never touches the development database. The C4
harness applies the baseline and C1 first, then the C4 migration; the C3
harness applies the baseline, C1 and C4 first, then the C3 migration.

The same checks are available to pytest, but only when a throwaway database
is pointed at:

```bash
docker compose exec -T db createdb -U ice_track ice_track_c1_test
docker compose exec -T db createdb -U ice_track ice_track_c4_test
cd backend
TEST_DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track_c1_test \
  python -m pytest tests/test_c1_schema.py -v
TEST_DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track_c4_test \
  python -m pytest tests/test_c4_schema.py -v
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

### Shipment retention (SHP-011)

A shipment's status information is retained until 30 days past the **later**
of full delivery and receipt of payment. The requirement sets a *minimum*
retention period, not a duty to delete — so the row is simply kept, and a
delete is refused only before the window has passed.

`public.guard_shipment_retention()` is a `BEFORE DELETE` trigger on
`shipments`. It raises with the custom SQLSTATE `ICE01` and the message
`ICE_RETENTION_HOLD` when:

- `delivered_at` or `payment_received_at` is null — the milestone has not
  occurred yet, so the row is still held;
- or `now()` is earlier than
  `greatest(delivered_at, payment_received_at) + interval '30 days'`.

The custom SQLSTATE lets the API answer with an honest `409` instead of a
`500`.

The guard applies to the `orders → shipments` cascade as well: deleting an
order would otherwise erase the shipments with it, which would defeat the
retention rule. So the same refusal answers an order teardown.

`payment_received_at` is C4-owned for now. ORD-015 (payment dates) belongs
to C3, and C3 will populate this column when it records an order payment.

### The shipping catalogue (SHP-004/005/006)

`regions` is **global** reference data — geography, like `product_flavors`.
Every authenticated user can read it, and any organization's admin may write
it.

`shipping_methods`, `shipping_vendors` and `shipping_rates` are
**org-scoped**: they are one organization's commercial arrangements, so each
carries `org_id` and an admin only ever sees and edits their own.

### Shipping cost comes from the rate

A box's `shipping_cost` is the matching `shipping_rates.rate`, and
`shipments.shipping_cost` is the sum of its boxes. A client-supplied cost is
never written — the same rule C3 applies to order totals. The rate row is
also the authorization record: a vendor may carry a method when their
`shipping_type` agrees and a rate names that vendor, method and region.

## C5 trouble ticket migration

Migration 05 extends the existing ticket table and backfills report dates and known
sources. Earlier order shortage reports carry neither a customer link nor attempted
lines in the old schema. Earlier inventory movements remain in the ledger. The
ticket trigger covers defect and spoilage removals recorded after the migration.

Rollback 05 keeps the ticket rows and baseline fields, including status and
any shipment incident links. It drops C5-specific metadata and the problem
guide, so export those records before rolling back if they need to be retained.
