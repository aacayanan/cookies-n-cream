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

Accounts are created by invitation only (DEC-003). Until an admin exists,
bootstrap one with the seed script (idempotent — safe to re-run):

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