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
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── meeting-notes/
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

Customer records are scoped to the caller's organization: both roles can read,
and admins can create/update/delete. Each customer has a status (`preferred`,
`ok`, `shaky`), which will drive the order-size limits in order entry
(ORD-012), plus separate shipping and billing addresses. Name search accepts
`*` (any run of characters) and `?` (exactly one); a literal `%` or `_` is
matched as text.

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
  < backend/db/init/02_20261202_c1_schema_expansion.sql
```

Rolling back:

```bash
docker compose exec -T db psql -U ice_track -d ice_track -v ON_ERROR_STOP=1 -f - \
  < backend/db/down/02_20261202_c1_schema_expansion.down.sql
```

Resetting the database from scratch (drops all data, then re-applies every
migration and re-seeds the admin account):

```bash
docker compose down -v
docker compose up -d db
docker compose exec backend python db/seed_dev.py
```

Verifying the schema against a real Postgres — the harness creates and drops
its own scratch database, so the development database is untouched:

```bash
bash backend/db/verify/verify_c1_schema.sh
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