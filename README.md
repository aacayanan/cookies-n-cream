# ICE TRACK

ICE TRACK is a web application for managing customers, orders, inventory, shipments, and trouble tickets.

## Technology

- React and Vite
- JavaScript
- React Router
- Python 3.11
- Flask
- PostgreSQL (locally hosted, via Docker Compose)
- Docker Compose

## Project Structure

```text
cookies-n-cream/
├── backend/
│   ├── app.py
│   ├── db/
│   │   ├── demo_data.py     # deterministic six-month demo dataset
│   │   └── seed_demo.py     # reset + migrate + seed command
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── meeting-notes/
├── DEMO.md                  # live-demo data, accounts and walkthrough
├── Makefile                 # make demo
├── docker-compose.yml
└── README.md
```

## Requirements

Install:

- Node.js 24
- npm 11
- Python 3.11
- Git
- Docker Desktop (optional)

Check your versions:

```bash
node -v
npm -v
python3 --version
git --version
```

## First-Time Setup

Clone the repository:

```bash
git clone https://github.com/aacayanan/cookies-n-cream.git
cd cookies-n-cream
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

The frontend runs at:

```text
http://localhost:5173
```

### Backend

Open a second Terminal from the project root:

```bash
cd backend
python3 -m venv env
source env/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

The backend runs at:

```text
http://127.0.0.1:5000
```

## API Endpoints

| Method | Endpoint | Purpose | Database required? |
|---|---|---|---|
| GET | `/api/health` | Confirms the backend is running | No |
| POST | `/api/login` | Signs in with email/password | Yes |
| POST | `/api/signup` | Retired — always 410 (accounts are invitation-only, DEC-003) | No |
| POST | `/api/logout` | Revokes the caller's session server-side | Yes |
| POST | `/api/invitations` | Creates a single-use invitation link (admin only) | Yes |
| GET | `/api/invitations` | Lists the organization's invitations (admin only) | Yes |
| POST | `/api/invitations/<token>/accept` | Redeems an invitation and creates the account | Yes |
| GET | `/api/inventory` | Retrieves inventory records (Bearer token required) | Yes |
| GET | `/api/customers` | Lists the org's customers; `?search=` supports `*`/`?` wildcards (DEC-020) | Yes |
| GET | `/api/customers/<id>` | Retrieves one customer with shipping/billing addresses | Yes |
| POST | `/api/customers` | Creates a customer (admin only) | Yes |
| PUT | `/api/customers/<id>` | Updates a customer and its addresses (admin only) | Yes |
| DELETE | `/api/customers/<id>` | Deletes a customer (admin only; 409 when orders reference it) | Yes |
| GET | `/api/orders` | Lists the organization's orders with lines, totals, payment dates and fulfillment | Yes |
| GET | `/api/orders/<id>` | One order with lines, addresses, payments and shipments | Yes |
| POST | `/api/orders` | Creates an order, prices it server-side and reserves its stock (both roles) | Yes |
| PATCH | `/api/orders/<id>` | Edits order metadata/lines; bills incurred shipping after shipment (admin only) | Yes |
| POST | `/api/orders/<id>/cancel` | Cancels an unfinished order and releases its reservations (admin only) | Yes |
| POST | `/api/orders/<id>/payments` | Records a payment date and syncs it to the order's shipments (admin only) | Yes |
| POST | `/api/orders/availability` | Read-only stock check with available quantity and expected replenishment date | Yes |
| POST | `/api/orders/shortage-ticket` | Raises a user-requested trouble ticket when stock is short | Yes |
| GET | `/api/shipments` | Lists the organization's shipments; filters for customer, city, address, status and dates | Yes |
| GET | `/api/shipments/<id>` | One shipment with its boxes, activity history and loss/damage records | Yes |
| POST | `/api/shipments` | Creates a shipment with its boxes (admin only) | Yes |
| PUT | `/api/shipments/<id>` | Updates a shipment's status and details | Yes |
| POST | `/api/shipments/<id>/events` | Appends an entry to the shipment's activity history | Yes |
| POST | `/api/shipments/<id>/loss-damage` | Records a lost or damaged box and opens a trouble ticket (admin only) | Yes |
| GET | `/api/shipping/regions` | Lists the destination regions (global; every role may read) | Yes |
| POST/PUT/DELETE | `/api/shipping/regions` | Maintains the destination regions (admin only) | Yes |
| GET | `/api/shipping/methods` | Lists the organization's shipping methods | Yes |
| POST/PUT/DELETE | `/api/shipping/methods` | Maintains the shipping methods (admin only) | Yes |
| GET | `/api/shipping/vendors` | Lists the organization's shipping vendors | Yes |
| POST/PUT/DELETE | `/api/shipping/vendors` | Maintains the shipping vendors (admin only) | Yes |
| GET | `/api/shipping/rates` | Lists the organization's shipping rates | Yes |
| POST/PUT/DELETE | `/api/shipping/rates` | Maintains the shipping rates (admin only) | Yes |
| GET | `/api/shipping/options` | The methods and authorized vendors valid for a destination region | Yes |
| GET | `/api/reports/shipments/ready-to-ship` | Shipment-status report: active orders ready for shipment | Yes |
| GET | `/api/reports/shipments/shipped-not-delivered` | Shipment-status report: active orders shipped but not delivered | Yes |
| GET | `/api/reports/shipments/lost-damaged` | Lost and damaged shipments in a period, with totals | Yes |

Customer records are scoped to the caller's organization: both roles can read,
and admins can create/update/delete. Each customer has a status (`preferred`,
`ok`, `shaky`), which will drive the order-size limits in order entry
(ORD-012), plus separate shipping and billing addresses. Name search accepts
`*` (any run of characters) and `?` (exactly one); a literal `%` or `_` is
matched as text.

Shipments are scoped to the caller's organization the same way. Every role
may read a shipment, its boxes and its activity history; admins create
shipments, record lost or damaged boxes and maintain the shipping catalogue,
while members may only acknowledge a shipment (set it `delivered` or `delayed`)
or add a note to its history. Each box records its own shipping method and
vendor, and the shipping cost is always derived from the maintained rate for
that method, vendor and region — a client-supplied cost is ignored. A
customer's shipping address cannot be changed once the customer has a
shipment, so a shipped destination is never rewritten.

The shipping catalogue is maintained by admins: `regions` is global geography,
while methods, vendors and rates belong to the organization. A vendor is only
offered for a method when their shipping types agree and a rate exists for
the destination region.

Shipment status information is retained until 30 days past the later of full
delivery and receipt of payment; a database trigger refuses the deletion
before then, and the API answers with a `409` rather than a `500`.

Orders are scoped to the caller's organization. Both roles create and read
orders; modifying, cancelling and recording payments are admin-only. An order
carries multiple inventory lines, a requested shipping type, desired-receipt
and expected-ship dates, and server-computed totals — a client-supplied price,
total or shipping cost is ignored. Entry reserves the requested stock
atomically (the conditional `quantity_committed` update plus an auditable
`inventory_reservations` row); a shortage returns the available quantity and
the next planned-receipt date, and the user may raise a trouble ticket.
Order-size limits follow the customer status: preferred unlimited, OK up to
$3,000, shaky up to $500. Cancelling an unfinished order releases its
reservations; cancelling or modifying after shipment bills the shipping
already incurred (ORD-014), and a recorded payment date is mirrored to the
order's shipments for retention (ORD-015). See DEC-023.

Test the health endpoint:

```bash
curl http://127.0.0.1:5000/api/health
```

Expected response:

```json
{
  "status": "ok"
}
```

The root address `/` currently has no route. Receiving `404 Not Found` at `http://127.0.0.1:5000/` is expected.

## Database Configuration

The app uses a locally-hosted PostgreSQL database. Start it with Docker
Compose (the schema in `backend/db/init/01_schema.sql` is applied
automatically on first start):

```bash
docker compose up -d db
```

Create `backend/.env` (see `backend/.env.example`):

```env
DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track
```

Notes:

- Never commit `.env`.
- The compose defaults are dev-only credentials for a local database —
  they are not secrets.
- If port 5432 is already taken (e.g. a Homebrew Postgres), change the
  published port in `docker-compose.yml` and update `DATABASE_URL` to match.
- Manual fallback without Docker: run the schema against any Postgres with
  `psql "$DATABASE_URL" -f backend/db/init/01_schema.sql`.

### Schema changes and migrations

The schema is a set of SQL files under `backend/db/init/`, applied in
filename order when the compose `db` service first starts on an empty volume.
`01_schema.sql` is the baseline; later changes are added as new forward
migrations with a paired rollback in `backend/db/down/`.

The init hook only fires on an **empty** volume, so applying a migration to
an existing database is a manual step:

```bash
docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
  < backend/db/init/03_20261202_c4_shipments.sql
```

Rolling back:

```bash
docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
  < backend/db/down/03_20261202_c4_shipments.down.sql
```

Resetting the database from scratch is one command:

```bash
make demo
```

It drops and recreates the `public` schema, applies every migration in
`backend/db/init/`, and loads the six-month demo dataset (three branches,
customers, orders, shipments, payments, inventory movements and tickets). It is
safe to re-run and is the recommended recovery during a presentation. See
[DEMO.md](DEMO.md) for the dataset, accounts and guided walkthrough.

For a bare development database instead (one organization, the admin account
and the shipping catalogue only), use the original seed:

```bash
docker compose down -v
docker compose up -d db
docker compose exec backend python db/seed_dev.py
```

`seed_demo_shipment.py` remains available as a tiny, opt-in order/shipment
fixture on top of `seed_dev.py`:

```bash
docker compose exec backend python db/seed_demo_shipment.py
```

Verifying the schema against a real Postgres — the harness creates and drops
its own scratch database, so the development database is untouched:

```bash
bash backend/db/verify/verify_c1_schema.sh
bash backend/db/verify/verify_c4_schema.sh
```

`backend/db/init/README.md` has the full convention, including the rules the
inventory tables depend on (never write `inventory_items.quantity_on_hand`
directly — call `apply_inventory_movement()` so the movement ledger and the
counter stay in step).

When the database is unreachable, the API returns:

```json
{
  "error": "Database is unavailable"
}
```

## Starting the Project Again

Frontend Terminal:

```bash
cd frontend
npm run dev
```

Backend Terminal:

```bash
cd backend
source env/bin/activate
python app.py
```

Stop either server with `Control + C`.

Exit the Python environment with:

```bash
deactivate
```

## Docker

Make sure Docker Desktop is running.

From the project root:

```bash
docker compose up --build
```

Services:

```text
Frontend: http://localhost:5173
Backend:  http://localhost:5000
```

Stop the containers:

```bash
docker compose down
```

## Demo Dataset (live demo)

For a presentation-ready dataset, run the single reset-and-seed command from
the project root:

```bash
make demo
```

It ensures the database is healthy, rebuilds the backend image if needed,
drops and recreates the schema, applies every migration, and loads six months
of deterministic demo data: three branch organizations on a shared product
catalogue with per-location shipping prices, 72 customers, 370 orders,
shipments, payments, stock movements, reports and 100+ trouble tickets.

Then start the stack and sign in with `admin@dev.local` / `dev-admin-123` (or
`member@dev.local` / `dev-member-123` for the member view):

```bash
docker compose up -d --build
```

[DEMO.md](DEMO.md) has the full data summary, all branch accounts, the guided
walkthrough and the recovery steps (including `make demo-reset-volume` if the
Postgres volume ever needs to be dropped).

## Trying the Shipment Module (C4)

The shipment module needs the C4 migration and seed data. On a fresh volume the
migration applies automatically; on an existing volume, apply it by hand (see
[Schema changes and migrations](#schema-changes-and-migrations)).

```bash
docker compose exec backend python db/seed_dev.py            # admin + shipping catalogue
docker compose exec backend python db/seed_demo_shipment.py  # demo customer/order/shipment
```

Sign in as the seeded admin (`admin@dev.local` / `dev-admin-123` by default, both
overridable through `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD`) and walk the module:

| # | Where | What to check |
|---|---|---|
| 1 | **Shipping settings** (`/shipping-settings`, admin only) | The four tabs (Regions, Methods, Vendors, Rates) load. Add, edit and delete an entry. Deleting a method or vendor that a shipment uses returns a 409 "in use" message. Members do not see the page in the sidebar and are refused by the API. |
| 2 | **Customers → a customer → Edit** | Each address has a **Region** select fed by the global region list. Save and reload; the region persists. |
| 3 | **Shipments → New shipment** | Pick an order. Its lines show the quantity still unshipped. Choose a destination region, then add a box: only methods and authorized vendors valid for that region are offered, each with its rate and vendor rating. The shipping cost updates from the rate — typing a cost in the request is ignored. |
| 4 | **Shipment detail** | The box table shows the box number, method, vendor and cost. Change the status (admin) and watch the **activity history** grow (NB-004). A member may only move a shipment to *delivered* or *delayed* and add a note. |
| 5 | **Shipment detail → Record loss/damage** | Enter a problem type, description, vendor and cost. The record appears with a linked **trouble ticket** in the trouble-ticket module. |
| 6 | **Shipment detail → reshipment** | Create a reshipment from a lost shipment; the new shipment points back at the original. |
| 7 | **Customers → edit the shipped customer's shipping address** | The save is refused with 409 until the address matches what shipped (GEN-030). Billing-address and non-address edits still save. |
| 8 | **Shipment detail → delete inside the retention window** | Refused ("retained for 30 days after delivery and payment"). A shipment with a null delivery or payment milestone is never released. |
| 9 | **Shipments → Reports** | *Ready to ship*, *Shipped not delivered* (with a shipped-date range) and *Lost / damaged* (with a period) all render. A reversed date range is a 400. |

The same paths are covered offline by `backend/tests/test_shipments.py`,
`test_shipping_catalog.py` and `test_reports_shipments.py`, and against a real
Postgres by `backend/db/verify/verify_c4_schema.sh`.

## Team Git Workflow

Do not develop directly on `main`.

Before starting new work:

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/short-description
```

Examples:

```text
feature/inventory-api
fix/backend-configuration
docs/update-readme
```

Check your branch:

```bash
git branch --show-current
```

Review changes before committing:

```bash
git status
git diff
git diff --check
```

Create a focused commit:

```bash
git add .
git commit -m "Brief description of the change"
git push -u origin your-branch-name
```

Then open a pull request into `main`.

## Before Opening a Pull Request

Confirm that:

- The frontend starts successfully.
- The backend starts successfully.
- `/api/health` returns `{"status":"ok"}`.
- No credentials or `.env` files are included.
- `git diff --check` reports no problems.
- The README is updated when setup steps change.
- The pull request explains what changed and how it was tested.

## Common Problems

### `ModuleNotFoundError`

Activate the backend environment and reinstall the requirements:

```bash
cd backend
source env/bin/activate
python -m pip install -r requirements.txt
```

### `/api/inventory` returns `503`

The backend is running, but the database is unreachable. Start it with
`docker compose up -d db` and check `DATABASE_URL` in `backend/.env`.

### The frontend dependencies changed unexpectedly

Use:

```bash
npm ci
```

Use `npm install` only when intentionally adding or updating a frontend dependency.

### Port 5000 is already in use

Stop the other process using port 5000, then restart the Flask backend.