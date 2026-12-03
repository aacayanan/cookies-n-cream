# ICE TRACK live demo

This guide turns a clean checkout (or a database a previous demo left in a
mess) into the same mature, six-month-old business in one command.

- **One command:** `make demo`
- **What it produces:** three branch organizations sharing one product
  catalogue, ~72 customers, 370 orders with full history, shipments, payments,
  stock movements and 100+ trouble tickets.
- **How to recover:** run `make demo` again. The dataset is deterministic.

> `make demo` is destructive. It drops and recreates the `public` schema of the
> database in `DATABASE_URL`, then applies every migration under
> `backend/db/init/` and seeds fresh data. The seed script refuses a non-local
> database unless you explicitly pass `--allow-remote`.

---

## 1. Start the demo

> [!TIP]
> **Say this:** "The whole environment rebuilds with one command. `make demo`
> drops the schema, replays every migration and seeds six months of history —
> and because the seed is deterministic, I can run it mid-demo and be back on
> exactly the same data in twenty seconds."

Prerequisites: Docker Desktop is running, and ports 5173 (frontend), 5000
(backend) and 5432 (Postgres) are free.

```bash
make demo
```

`make demo` does four things:

1. starts the `db` service and waits for its healthcheck;
2. builds/uses the backend image;
3. drops and recreates the `public` schema;
4. applies all migrations in `backend/db/init/` and writes the demo dataset in
   one transaction.

The equivalent without `make`:

```bash
docker compose up -d --wait db
docker compose run --rm --build backend python db/seed_demo.py
```

Then start the application:

```bash
docker compose up -d --build
```

| Service | URL |
| --- | --- |
| Frontend | <http://localhost:5173> |
| Backend health | <http://localhost:5000/api/health> |
| Postgres | `localhost:5432` (`ice_track` / `ice_track_dev`) |

The seed prints a summary and the sign-in details every time it runs.

---

## 2. Demo accounts

> [!TIP]
> **Say this:** "Three branches, two roles, one password per role. I will show
> the admin view, the member view, and one admin in each of the other two
> branches to compare pricing."

All demo accounts share one password per role (override with
`SEED_ADMIN_PASSWORD` / `SEED_MEMBER_PASSWORD` when running the seed).

| Email | Password | Role | Branch |
| --- | --- | --- | --- |
| `admin@dev.local` | `dev-admin-123` | admin | Cookies & Cream Creamery (Seattle) |
| `marcus.bell@cookiesandcream.example` | `dev-admin-123` | admin | Cookies & Cream Creamery (Seattle) |
| `member@dev.local` | `dev-member-123` | member | Cookies & Cream Creamery (Seattle) |
| `tomas.ortega@cookiesandcream.example` | `dev-member-123` | member | Cookies & Cream Creamery (Seattle) |
| `west.admin@cookiesandcream.example` | `dev-admin-123` | admin | Cookies & Cream Mountain West (Denver) |
| `east.admin@cookiesandcream.example` | `dev-admin-123` | admin | Cookies & Cream New England (Boston) |
| `jordan.lee@cookiesandcream.example` | `dev-member-123` | member | Deactivated — sign-in is refused |

Other invited staff exist in the database; the accounts above are the ones
worth showing. The two extra branch admins are how you demonstrate that the
same global catalogue carries **different shipping prices per location**.

### What is in the database

| Data | Count |
| --- | --- |
| Organizations / staff profiles | 3 / 12 (one deactivated) |
| Customers with shipping + billing addresses | 72 (32 Seattle, 14 Mountain West, 26 New England) |
| Flavours / container sizes / inventory SKUs | 6 / 4 / 24 |
| Orders / order lines / reservations | 370 / 962 / 962 |
| Shipments / boxes / activity events | 358 / 571 / 1,364 |
| Recorded payments | 364 |
| Inventory movements | 1,029 |
| Planned receipts (received, planned, cancelled) | 62 |
| Trouble tickets (manual, inventory, shipment, order shortage) | 101 |
| Ticket status transitions | 244 |
| Shipping methods / vendors / rate rows | 54 / 72 / 144 |
| Invitations (pending, accepted, expired) | 6 |

The history spans **182 days** ending today. The exact numbers stay the same
when you reseed on the same day; the dataset is anchored to the current date,
so `next week's demo` slides the window forward.

---

## 3. Guided walkthrough

Suggested order: about 25–30 minutes, admin first, then member.

> Order, ticket and tracking numbers below are from the seed's anchor day
> (2026-12-03). The dataset slides forward with today's date, so if you run it
> later, use the top/newest row or the customer search named in each step; the
> shape of the story is the same.

### 3.0 Presenter cheat sheet

The green **Say this** box under each step is the one-liner to read out loud.
The rest of the step is what to click.

| # | Screen | The one-liner |
| --- | --- | --- |
| 3.1 | Dashboard | "Six months of real business, every number a live query." |
| 3.2 | Customers | "72 real customers — and the search does wildcard glob." |
| 3.3 | Inventory | "One catalogue, live stock; a bad pint files its own ticket." |
| 3.4 | Orders | "Server-priced, atomically reserved, limits enforced in code." |
| 3.5 | Shipments | "Box-level carriers, and the lost-box → ticket → reshipment story." |
| 3.6 | Trouble tickets | "The app raises its own tickets from four different causes." |
| 3.7 | Reports | "Computed from the ledger and orders, not a summary table." |
| 3.8 | Shipping settings | "One catalogue, three branches, three different prices." |
| 3.9 | Administration | "The business rules are data, not hardcoded." |
| 3.10 | Roles and tenancy | "Permissions and isolation enforced by the API, not the UI." |

### 3.1 Dashboard (5 min)

Sign in as `admin@dev.local`. Open **Dashboard**.

> [!TIP]
> **Say this:** "Before I click anything — this is not a seeded toy. Every tile
> on this screen is a live query against a database with six months of history
> behind it: ~22 open orders, ~33 shipments in transit, 6 low-stock items, ~25
> open tickets, ~34 overdue invoices. Nothing on this page is a mock."

Point out:

- KPI tiles: **Open orders** (~22), **Shipments in transit** (~33), **Low-stock
  items** (6), **Open trouble tickets** (~25, including urgent ones).
- The **trend chart** defaulting to the last 30 days; switch to **90 days** to
  show the steady growth in orders and revenue (~$190k in the current window
  against ~$108k in the previous one).
- The alerts rail: delayed shipment, low stock, urgent ticket, overdue
  invoices (~34). Every alert is driven by real rows in the database.
- Recent orders and shipments, and the low-stock / open-ticket lists. Click
  through to prove the links land on the right record.

### 3.2 Customers (3 min)

Open **Customers**.

> [!TIP]
> **Say this:** "72 customers with real names, addresses, phone numbers and
> credit status. Search supports wildcards — `Ca*` is a glob, not a contains
> match — and it spans name, email and phone at once."

- Search `Frost` for **Frost & Flour Bakehouse**, or `Ca*` to show the DEC-020
  glob (`Cascadia Hotels Group`, `Cactus & Cream`, `Canyon Creamery`).
- Open **Frost & Flour Bakehouse**. Show the shipping and billing addresses,
  each with its destination region, the customer's status (Preferred / OK /
  Shaky), and the related orders and tickets.
- As admin, edit a customer. The **State** field is fed by the branch's
  customized value list (Washington/Oregon/California/…). Save and reload.
- Point out that customers are org-scoped: the Denver and Boston branches have
  their own books of business and cannot see these rows.

### 3.3 Inventory (3 min)

Open **Inventory**.

> [!TIP]
> **Say this:** "One catalogue shared by every location, but live stock. Salted
> Caramel Pint is at zero and five more sizes are at reorder level — and if I
> write off a defective tub, the ledger records it and the system opens the
> ticket for me."

- Six flavour cards, each with its photo and four sizes (Pint, Quart, Half
  Gallon, Gallon). Prices are server-side; the card shows live availability.
- Point out that **Salted Caramel Pint is out of stock**, and Mint Chocolate
  Chip Gallon, Salted Caramel Half Gallon, Strawberry Pint, Cookies & Cream
  Quart and Chocolate Gallon are at or below reorder level. The dashboard
  low-stock alert matches this list.
- As admin, use **Record removal** on any in-stock size. Choose *defective* or
  *spoilage* and save: the stock drops, a movement row is written, and a
  trouble ticket is opened and linked to the movement. Open **Trouble tickets**
  to show it.
- Reload the dashboard: the low-stock count changes if the removal crossed the
  threshold.

### 3.4 Orders (5 min)

Open **Orders** (newest first).

> [!TIP]
> **Say this:** "370 orders over six months. Prices and totals are computed on
> the server — the browser cannot influence them. Stock is reserved atomically
> the moment the order is placed, and the order limit is enforced from the
> customer's status, not a number typed into a field."

- Search by order number or customer name.
- Open the top order (for example #1269, *Bayview Grocers*). Show:
  - lines with server-computed unit prices and line totals,
  - the shipping charge derived from the destination rate,
  - fulfillment per line (unshipped / partial / full),
  - recorded payments and the amount still due,
  - the shipment history and destination snapshot.
- Open an order with **partial** fulfillment (for example #1262, *Desert Bloom
  Desserts*). Point out that partial shipment is derived from
  `shipment_box_items`, not a stored flag.
- As admin, record a payment on an open order: the order total, payment date
  and the shipment's retention milestone all update.
- As admin, try **Cancel** on an unshipped order: reservations are released and
  the totals zero out. A shipped order bills the freight already incurred
  (ORD-014) instead.
- Click **New order**. Pick a **Shaky** customer and add enough gallons to
  exceed the branch's Shaky limit ($750 in Seattle — changed from the $500
  default under Validation Settings). The server refuses with the limit and the
  current total. Then build a normal order under the limit; stock is reserved
  atomically and the order appears at the top of the list.
- Show that **members** can create and read orders but not edit, cancel or
  record payments.

### 3.5 Shipments and shipment reports (4 min)

Open **Shipments**.

> [!TIP]
> **Say this:** "358 shipments, each broken into boxes with its own carrier and
> cost, and a full activity history. And the edge cases are real: a box went
> missing, that filed a ticket automatically, and the replacement shipment
> links back to the original."

- Filter by customer (`Frost`), destination city (`Denver`), status
  (`delayed`), or a shipped-date range. The list shows the box count, carrier
  and destination.
- Open a **delivered** shipment: boxes with method/vendor/cost, the full
  activity history, and the destination snapshot. Change the status as admin;
  the history grows.
- Open a shipment with a **lost/damaged box** — filter Shipments by customer
  `Sun Valley` or open `PP-2026000136`. The primary branch has two (the seed
  adds a third elsewhere): show the loss record, its cost, and the linked
  trouble ticket. One of them also has a reshipment pointing back at the
  original.
- Try to delete a shipment inside the 30-day retention window: the API refuses
  with the retention message. Deleting the order is refused the same way.
- Open **Reports → Shipment reports**: *Ready to ship* (~5 packed shipments),
  *Shipped not delivered* with a date range, and *Lost / damaged* for a period.

### 3.6 Trouble tickets and ticket reports (4 min)

Open **Trouble tickets**.

> [!TIP]
> **Say this:** "101 tickets, and almost none of them were typed by a human.
> The system raises them itself — from a defective tub, a lost box, a stock
> shortage at order entry — and a human only picks them up and closes them."

- Show the mix of sources: **Manual report**, **Inventory**, **Shipment
  tracking**, and **Order entry**. Filter by status, problem type, customer and
  reported/resolved dates.
- Open a customer-reported ticket: the reporter is the customer, the ticket is
  linked to the order/shipment where applicable, and the typical-problem guide
  suggests recommended actions.
- As admin, move a ticket from **Open → Being worked → Closed**, entering a
  resolution and a resolved date. The status history is recorded.
- **Export CSV** downloads the filtered list.
- Open **Reports → Trouble ticket reports**: *Open right now* by priority and
  problem type, *Problems by period* (week/month/year, closed counts, average
  days to resolve), *Average open per day* over the last 90 days, and the CSV
  export of every ticket.

### 3.7 Financial and inventory reports (3 min)

Open **Reports**.

> [!TIP]
> **Say this:** "Every report is computed from the underlying rows — the
> movement ledger, the orders, the payments. There is no summary table to fall
> out of sync with the data."

- **Outstanding invoices** (as of today, terms = 21 days for Seattle, set under
  Validation Settings): ~52 invoices with a balance, ~34 overdue. Sort/filter
  by customer and change the *As of* date.
- **Inventory disposition** for the last 6 months, grouped by week/month:
  shipped vs defective vs spoilage. Show that it is drawn from the movement
  ledger, not a summary table.
- **Shipment reports** (covered above).

### 3.8 Shipping settings and multi-location pricing (4 min)

Open **Shipping settings** (admin only).

> [!TIP]
> **Say this:** "This is the headline. One shared product catalogue, three
> branches, and the *same* Pacific Northwest frozen lane is priced differently
> in each one — Seattle $54.24, Mountain West $51.36, New England $57.59.
> Same product, different market."

- Six destination regions, three methods per region and four vendors per
  region, each with its rating. Every method/vendor pairing carries **two rate
  revisions** (an older rate and a current one), so the rate history is real.
- **The multi-location story:** sign out, sign in as
  `west.admin@cookiesandcream.example` (Denver), then
  `east.admin@cookiesandcream.example` (Boston). Open the same **Rates** tab.
  The catalogue is identical, but the Pacific Northwest frozen rate differs by
  branch: **Seattle $54.24**, **Mountain West $51.36**, **New England $57.59**
  for Polar Parcel (current revision). This is the same product catalogue
  priced per location.
- Add/edit/delete a rate or vendor. Deleting a vendor or method still used by a
  shipment is refused with a 409 "in use" message.
- Open **Customers → a customer → Edit** and change the shipping region; the
  shipment form only offers methods and vendors authorized for that region.

### 3.9 Administration and settings (3 min)

Still as the Seattle admin.

> [!TIP]
> **Say this:** "The business rules are configuration, not code. Change the
> order limit, the invoice terms or the state dropdown here and the behaviour
> changes everywhere in the product — with one-click reset to the default."

- **Invite users**: pending invitations, an accepted one (linked to an existing
  account) and an expired one. Create a new invitation and show the one-time
  link.
- **Validation settings**: Seattle overrides the OK limit to **$3,500**, the
  Shaky limit to **$750** and invoice terms to **21 days**. Change one value
  and watch the order form's limit hint and the outstanding-invoices due dates
  move. **Reset to default** restores the built-in value.
- **Contextual help**: screen help on Customers/Orders/Tickets is customized
  for the branch; open the help panel and show the override.
- **Value lists**: the customer State list is restricted to the branch's
  shipping states (Seattle ~30 states, Denver Mountain West, Boston New
  England). Add or remove a value as admin.
- **Account**: the signed-in profile and organization.

### 3.10 Roles and tenancy (2 min)

> [!TIP]
> **Say this:** "Finally, access control. The sidebar hides admin pages, but
> that is cosmetic — the API enforces the same rules with 403s. And every list
> is scoped to one organisation, so the Denver branch never sees Seattle's
> customers."

- Sign out and sign in as `member@dev.local`. The sidebar hides **Shipping
  settings**, **Invite users** and **Validation settings**. The API refuses
  those endpoints with **403** if called directly.
- Try to sign in as `jordan.lee@cookiesandcream.example`: the account is
  deactivated and the login is refused with the deactivated message.
- Mention that every list, report and ticket is scoped to the signed-in
  organization; inventory is the one global catalogue (supplier stock).

---

## 4. Recovery between presentations

> [!TIP]
> **Say this:** "If anything gets messy during the demo, I do not repair it — I
> reset it. One command and the data is identical, because the seed is
> deterministic."

The demo is designed to be reset, not repaired.

| Situation | Recovery |
| --- | --- |
| A visitor changed data and you want a clean slate | `make demo` (about 20 seconds) |
| The database volume itself is in a bad state | `make demo-reset-volume` (drops the volume, then reseeds) |
| You changed a migration or the seed code | `make demo` again |
| The seed stops with a migration error | the schema was reset but the seed transaction rolled back; fix the error and re-run `make demo` |
| You only need to log in again | use the accounts above; sessions are not seeded |

`make demo` is safe to run repeatedly: it drops and recreates the schema every
time, so there are no duplicate-key or partial-state problems.

If the frontend cannot reach the API:

```bash
curl http://localhost:5000/api/health
# {"status":"ok"}
```

On macOS, **AirPlay Receiver** listens on port 5000 and can shadow the backend
(you will see an `AirTunes` server header instead of ICE TRACK). Turn off
*System Settings → General → AirDrop & Handoff → AirPlay Receiver*, or change
the backend port mapping and `VITE_API_URL` together.

---

## 5. How the seed works

| File | Role |
| --- | --- |
| `backend/db/demo_data.py` | Pure, seeded generator: every row, deterministic UUIDs, no database. Takes `seed` and an optional `today`/`now`. |
| `backend/db/seed_demo.py` | Safety checks, schema reset, all `backend/db/init/*.sql` migrations, then the writer. |
| `Makefile` | `make demo` / `make demo-reset-volume`. |
| `backend/tests/test_demo_seed_data.py` | Offline checks for volume, dates, references, ledger math, reservation counters, totals and multi-location rates. |

The writer goes through `apply_inventory_movement()` for every stock change, so
the ledger and `inventory_items.quantity_on_hand` stay in step; it backdates the
business timestamps afterwards to build the six-month history. Reservations,
totals, payments and shipment contents are generated together, so the API's
derived views (partial fulfillment, overdue invoices, dashboard counts) are
consistent on the first load.

To change the story, edit `demo_data.py` and re-run `make demo`. The RNG seed
can be overridden:

```bash
docker compose run --rm backend python db/seed_demo.py --seed 7
```

or pinned in the environment:

```bash
SEED_SEED=7 make demo
```

The dataset is anchored to the current UTC date. Passing `--today YYYY-MM-DD`
(and optionally a fixed clock through `build_plan(now=...)` in tests) makes it
reproducible for a specific date.

---

## 6. Quick verification

```bash
# Stack is healthy
curl -s http://localhost:5000/api/health

# Counts straight from Postgres (inside the container)
docker compose exec -T db psql -U ice_track -d ice_track -c \
  "select (select count(*) from orders) orders,
          (select count(*) from shipments) shipments,
          (select count(*) from trouble_tickets) tickets,
          (select count(*) from inventory_movements) movements;"

# The seed's own invariant tests
cd backend
source env/bin/activate
python -m pytest tests/test_demo_seed_data.py -q
```