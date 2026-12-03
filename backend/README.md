# Backend Setup

The backend uses Python and Flask.

## Create a virtual environment

From the project root:

```bash
cd backend
python3 -m venv env
```

## Activate the environment

```bash
source env/bin/activate
```

## Install dependencies

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

## Test

Open:

```text
http://127.0.0.1:5000/api/health
```

Expected response:

```json
{
  "status": "ok"
}
```

## Stop the server

Press:

```text
Ctrl + C
```

## Seed the dev organization and admin

For a presentation-ready database, use the one-command demo seed from the
repository root instead of this section:

```bash
make demo          # reset schema, apply migrations, load six months of demo data
```

See [DEMO.md](../DEMO.md) for accounts and a guided walkthrough.

For a bare development database, accounts are created by invitation only
(DEC-003). Until an admin exists, bootstrap one with the seed script
(idempotent — safe to re-run):

```bash
docker compose up -d db
docker compose exec backend python db/seed_dev.py
```

Defaults (override with env vars `SEED_ORG_NAME`, `SEED_ADMIN_EMAIL`,
`SEED_ADMIN_PASSWORD`): organization `Cookies-n-Cream Dev`, admin
`admin@dev.local` / `dev-admin-123`. For a second dev organization, re-run
with different env vars.

Note: `docker compose down -v` wipes all data (schema included) — the init
script re-applies on the next `up`, but seeding must be done again.

## Exit the virtual environment

```bash
deactivate
```
## Trouble tickets (C5)

Apply [migration 05 and its rollback convention](db/init/README.md) before
running the ticket API on an existing local database. The **Trouble tickets**
page supports internal and customer reports and shows the source of reports
from order entry, inventory, and shipment tracking.

| API | Behavior |
| --- | --- |
| `GET /api/trouble-tickets` | Filters include `customer` (case-insensitive name substring), `problem_type` (case-insensitive exact match), `status`, and dates. Use `reported_on` or `resolved_on` for an exact date and `reported_from`, `reported_to`, `resolved_from`, `resolved_to` for inclusive ranges. Dates use UTC and `YYYY-MM-DD`. |
| `POST /api/trouble-tickets` | Creates an open manual ticket. Send `title`, `description`, and either `problem_type` or `typical_problem_id`. For a customer report, send `reporter_kind: "customer"` and the reporting `customer_id`. An internal report uses the signed-in user's name. |
| `GET/PATCH/DELETE /api/trouble-tickets/<id>` | Reads, edits, or deletes a selected ticket. Both roles read their organization. Members edit their own manual reports. Organization admins manage lifecycle and deletion. A close records a resolution and date. Reopening clears the resolved date. |
| `GET/POST /api/ticket-problems` | Reads the organization's typical problems and recommended actions or adds a typical problem as an admin. |
| `PATCH/DELETE /api/ticket-problems/<id>` | Admins rename or delete a problem. |
| `POST /api/ticket-problems/<id>/actions` and `PATCH/DELETE /api/ticket-problems/<id>/actions/<action_id>` | Admins maintain recommended actions per problem. |
| `POST /api/inventory/<id>/removals` | Admin records a positive removal quantity with disposition `defective` or `spoilage`. The stock decrement, movement, and linked ticket commit together. |

The API and UI use Open (`open`), Being worked (`in_progress`), and Closed
(`closed`). The API displays and filters legacy `resolved` rows as Closed.
The existing order shortage and shipment loss/damage endpoints now use the
shared ticket writer. A shortage report keeps the customer and attempted
lines because the failed order has no saved order ID. Shipment reports retain
the incident link and associated order and shipment IDs.

Database-backed validation is in `tests/test_c5_tickets.py`. The suite
rebuilds the schema in the disposable `TEST_DATABASE_URL` database, checks
manual and module-generated tickets and queries, and exercises migration
rollback and reapplication. Use an empty test database named
`ice_track_*_test`.
