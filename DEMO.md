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

## 3. 10-minute guided walkthrough

**Target time:** ~10 minutes (7 steps: Seattle admin first, then member comparison & security check).

> Order, ticket and tracking numbers below are from the seed's anchor day
> (2026-12-03). The dataset slides forward with today's date, so if you run it
> later, use the top/newest row or the customer search named in each step; the
> shape of the story is the same.

> [!NOTE]
> **What makes this more than basic CRUD (the "wow" moments):**
> 1. **Instant token revocation & 5-minute idle guard:** Every request checks a server-side session row — signing out or expiring immediately invalidates the bearer token (`401`), even if someone saved it.
> 2. **Race-condition-proof reservations & tamper-proof pricing:** Prices are never trusted from the browser, and two concurrent orders cannot oversell the same tub.
> 3. **Cross-module automation:** Writing off a defective tub in Inventory or logging a lost box in Shipments automatically writes an immutable ledger entry and opens a linked Trouble Ticket.
> 4. **Database-enforced 30-day retention:** A PostgreSQL trigger (`ICE01`) blocks deleting a shipment until 30 days after both delivery and payment.
> 5. **One catalogue, three branch markets:** Seattle, Denver, and Boston share the same products, but each branch has isolated customers, orders, and shipping rates.

> [!WARNING]
> **Avoid these live-demo traps** (documented partials in
> `meeting-notes/Project_Notebook.md`):
> - **Shipping settings:** Create and delete exist, **not edit** (`R-015`).
> - **Shipments:** `shipped_at`/`delivered_at` are not written by the API, so
>   don't filter live shipments by shipped date (`R-014`), and don't present
>   *Ready to ship* as live order flow (`R-014`). View the seeded reshipment
>   (`PP-2026000136`) rather than trying to create one (`R-015`).
> - **Inventory:** Committed stock is not shown on the Inventory cards, and
>   there is no item create/retire or planned-receipt UI (`R-012`). Use
>   **Record removal** instead.
> - **Orders:** New Order shows **$0 shipping** until a shipment is created
>   (`R-016`, `DEC-023`).
> - **Help & Print:** Print is hidden while editing a record. Help is on
>   Customers, Orders, Trouble Tickets, and Reports — not Dashboard, Inventory,
>   Shipments list, or Settings (`R-017`).

### 3.0 Presenter cheat sheet

| # | Time | Screen | Focus |
| --- | --- | --- | --- |
| 3.1 | 0:00 – 1:15 | Dashboard | Live 6-month KPIs, 90-day trend, 5-min idle timer |
| 3.2 | 1:15 – 2:45 | Customers | `Ca*` & `555*` glob search, Print/Help, F4 list, **Preferred/OK/Shaky** limits |
| 3.3 | 2:45 – 4:15 | Inventory → Tickets | Live stock + **Record removal** → auto trouble ticket |
| 3.4 | 4:15 – 6:00 | Orders | Partial fulfillment, server pricing, Shaky $750 limit, atomic reservation |
| 3.5 | 6:00 – 7:30 | Shipments | Boxes, timeline, lost box → auto-ticket + reshipment, 30-day retention |
| 3.6 | 7:30 – 8:30 | Tickets & Reports | 4 ticket sources, Excel CSV export, ledger-backed reports |
| 3.7 | 8:30 – 10:00 | Admin vs. Member & Security | Role differences across screens, 403 API enforcement, token expiry |

---

### 3.1 Dashboard & Live Data (0:00 – 1:15)

**Do & Say:**
- **Sign in as `admin@dev.local` (`dev-admin-123`) on Dashboard and point to the 4 KPI tiles:**
  > "This is ICE TRACK — a live, six-month operational dataset for Tom & Adam's Ice Cream, not a static mockup. Everything you see here — open orders, shipments in transit, low-stock items, and open trouble tickets — is queried live from PostgreSQL in under 50 milliseconds."
- **Switch the trend chart from `30 days` to `90 days`, then point to the Alerts rail and the top-right countdown badge:**
  > "Switching to 90 days shows real growth over the last quarter, and every alert on the right — like overdue invoices or delayed shipments — links straight to the underlying record. Also notice the countdown in the top right: for security, any unattended workstation automatically signs out after 5 minutes of inactivity."

**Decisions:**
- `DEC-005`: Migrated off Supabase to local PostgreSQL 17 with self-managed bcrypt auth and backend-issued opaque bearer session tokens in `sessions`.
- `DEC-004`: 5-minute idle timeout (`SESSION_IDLE_TIMEOUT`), shared across browser tabs via `localStorage` and enforced server-side.

**How it works:**
- `GET /api/dashboard` computes all KPIs, trends, and alerts in one query against `orders`, `shipments`, `inventory_items`, and `trouble_tickets`.
- `make demo` deterministically seeds 3 branches, 72 customers, 370 orders, 358 shipments, 1,029 inventory movements, and 101 tickets.

---

### 3.2 Customers, Glob Search & Credit Status (1:15 – 2:45)

**Do & Say:**
- **Open Customers. Type `Ca*` in the search box:**
  > "Customer information is entered once and reused across orders, shipments, and tickets. Our search uses wildcard glob syntax — `*` matches any sequence of characters and `?` matches a single character — so `Ca*` finds Cascadia Hotels Group, Cactus & Cream, and Canyon Creamery."
- **Clear the box and type 6-2**`*`**:**
  > "And that same search spans all customer metadata at once — name, email, and phone number — so searching `555*` immediately pulls up matching phone records."
- **Point out the Print button on the Customers list (or open *Frost & Flour Bakehouse* in view mode), then click *Edit*, place the cursor in *State*, press `F4` (or `Alt+↓`), and open the *Help* panel:**
  > "Any report or customer view can be previewed and printed cleanly with headers. When editing, pressing F4 opens the branch's maintained list of valid states, and the Help panel gives context-sensitive guidance right on the screen."
- **Point to the *Status* field (`Preferred` / `OK` / `Shaky`) before leaving:**
  > "Each customer also carries a credit status — Preferred, OK, or Shaky — which automatically controls how large an order they're allowed to place. Here in Seattle, Preferred is unlimited, OK is capped at $3,500, and Shaky is capped at $750. And once a customer has a shipment, their shipping address is locked so past deliveries can't be rewritten."

**Decisions:**
- `DEC-020`: Wildcard glob syntax (`*` → `%`, `?` → `_`, literal `%`/`_`/`\` escaped) translated to parameterized `ILIKE` across name, email, and phone.
- `DEC-018` / `DEC-022`: Separate `customer_addresses` (`shipping`/`billing`); changing a shipping address after a shipment returns `409 Conflict` (`GEN-030`).

**How it works:**
- `F4` / `Alt+↓` reads org-scoped `value_list_items`; Help reads `help_content` overrides (Print is hidden while in edit mode).
- `customers.name` is stored as free text so hyphenated names (e.g., `Mary-Jane Smith-Lee`) are preserved verbatim.

---

### 3.3 Inventory → Auto Trouble Ticket (2:45 – 4:15)

**Do & Say:**
- **Open Inventory and point to *Salted Caramel Pint* (out of stock) and the low-stock badges:**
  > "The product catalogue is shared across all branches with live stock levels. Right now Salted Caramel Pint is out of stock and five other items are at reorder level, matching the dashboard alert."
- **Click *Record removal* on any in-stock item, choose *Defective* or *Spoilage*, save, and open *Trouble Tickets* to show the new ticket at the top:**
  > "When I write off a defective or spoiled tub, the system doesn't just subtract a number. It records an immutable entry in the movement ledger and automatically opens a linked trouble ticket — no manual re-entry needed."

**Decisions:**
- `DEC-002` (B1 revision): Inventory is global supplier stock readable by all authenticated users and writable by org admins.
- `DEC-018`: `quantity_on_hand` is only ever modified via `apply_inventory_movement()`, keeping the ledger and counter in sync.

**How it works:**
- `POST /api/inventory/<id>/removals` runs in one transaction: inserts an `inventory_movements` row, updates `quantity_on_hand`, and inserts a `trouble_tickets` row linked to the movement.

---

### 3.4 Orders, Partial Fulfillment & Limits (4:15 – 6:00)

**Do & Say:**
- **Open Orders and click a partial order (e.g., `#1262`, *Desert Bloom Desserts*). Point to the line-item fulfillment badges (`partial (X shipped)`) and payment history:**
  > "Here is an order with partial fulfillment. Notice that individual lines show exactly how many units have shipped so far while the rest remain reserved — that status isn't a manually toggled flag, it's calculated live from the actual shipment boxes. Line prices are also computed on the server, so the browser can never tamper with totals."
- **Click *New order*, pick a *Shaky* customer, add enough units to exceed `$750`, and submit to trigger the rejection:**
  > "Because this customer has a Shaky status, the server blocks any order over Seattle's $750 limit and tells us why."
- **Lower the quantity under `$750` and submit to create the order (optionally note *Salted Caramel Pint* shows available stock, next planned-receipt date, and a shortage-ticket button):**
  > "Once we're under the limit, stock is reserved atomically the instant the order is placed — so two people ordering at the exact same time can never oversell the same inventory. And if an item is out of stock, the user sees the next planned delivery date and can raise a shortage ticket on the spot."

**Decisions:**
- `DEC-023`: Line prices come from `inventory_items.unit_price`; shipping starts at `$0` at order entry and is added once a shipment is created; partial/full fulfillment is derived from `shipment_box_items`.

**How it works:**
- `POST /api/orders` uses a conditional `UPDATE inventory_items SET quantity_committed = quantity_committed + :n WHERE quantity_on_hand - quantity_committed >= :n` under row lock, plus an `inventory_reservations` row.
- Cancelling an unshipped order releases the reservation; cancelling after shipment bills incurred shipping (`ORD-014`).

---

### 3.5 Shipments, Loss/Damage & Retention (6:00 – 7:30)

**Do & Say:**
- **Open Shipments, filter by customer `Sun Valley` (or open `PP-2026000136`), and scroll through the boxes, activity timeline, and loss/damage section:**
  > "Shown here is all the shipping information for an order — each shipment is broken down into individual boxes with its own carrier, shipping method, and rate-derived cost, alongside a full activity timeline. We also have the ability to record a lost or damaged box right here, which automatically creates a trouble ticket and links any replacement reshipment back to the original. On top of that, the database blocks anyone from deleting a shipment until 30 days after both delivery and payment."

**Decisions:**
- `DEC-021`: `shipment_boxes` carry method/vendor/cost; destination address is snapshotted onto the shipment; `BEFORE DELETE` trigger `guard_shipment_retention()` raises SQLSTATE `ICE01` (`409`) inside the 30-day window.
- `DEC-022`: Status transitions follow a strict state machine (`pending → packed → shipped → in_transit → delivered`, with `delayed` branching).

**How it works:**
- `POST /api/shipments/<id>/loss-damage` atomically writes `shipment_loss_damage` and `trouble_tickets` in one transaction.

---

### 3.6 Trouble Tickets & Ledger-Backed Reports (7:30 – 8:30)

**Do & Say:**
- **Open Trouble Tickets, point to the 4 sources (Manual, Inventory, Shipment, Order entry), and click *Export CSV*:**
  > "Trouble tickets bring together both internal and customer-reported issues from every part of the business, complete with recommended resolution steps, full status history, and one-click CSV export ready for Excel."
- **Open Reports → *Outstanding Invoices* and *Inventory Disposition*:**
  > "Every report — from overdue invoices sorted by customer to inventory disposition over the last six months — is calculated directly from the underlying ledger and orders, so reports can never fall out of sync with the data."

**Decisions:**
- `DEC-018` / `DEC-021`: No pre-computed summary tables; reports query `inventory_movements`, `orders`, `order_payments`, `shipments`, and `ticket_status_history` directly.

**How it works:**
- CSV export includes UTF-8 BOM, CRLF line endings, and formula-injection sanitization for Excel.

---

### 3.7 Admin vs. Member & Session Security (8:30 – 10:00)

**Do & Say:**
- **Before signing out, open Browser DevTools → *Application* → *Local Storage* → `ice-track.session` (and `ice-track.lastActivity`), then click *Sign out*:**
  > "When you sign in, the backend issues a bearer session token stored here alongside the last-activity timestamp. The moment you sign out — or if the 5-minute idle timer expires — the server revokes that token in Postgres so it can never be reused, returning `401 Unauthorized` on any request."
- **Sign in as `member@dev.local` (`dev-member-123`) and point to the left sidebar:**
  > "Now I'm signed in as a Member instead of an Admin. Notice the sidebar immediately hides **Invitations**, **Shipping Settings**, and **Validation Settings** — and that's not just cosmetic, the API enforces `403 Forbidden` if a member calls those endpoints directly."
- **Click briefly through *Customers*, *Inventory*, *Orders*, and *Shipments* as the member:**
  > "Here are the exact differences between Admin and Member permissions across the app:
  > - **Customers & Inventory:** Members are read-only — they can browse customers and stock, but cannot add, edit, delete, or write off inventory.
  > - **Orders:** Members can place new orders and view their own branch's orders, but cannot edit, cancel, or record payments — cancellations go through Trouble Tickets.
  > - **Shipments:** Members can acknowledge delivery or delays and leave notes, but cannot create shipments or record loss/damage.
  > - **Isolation:** Every list is also scoped to this branch, and deactivated accounts like `jordan.lee@cookiesandcream.example` are blocked from signing in."

**Decisions:**
- `DEC-002` (B1 revision): Strict org-scoped tenancy (`org_id` on customers, orders, shipments, tickets, shipping catalogue) + API-layer `login_required` and `require_role` per-request profile checks.
- `DEC-003`: Open signup is retired (`410 Gone`), replaced by 7-day single-use hashed invitations.
- `DEC-005`: Backend issues opaque bearer tokens (`secrets.token_urlsafe(32)`) stored in `sessions` (`expires_at`, `revoked_at`, `last_seen_at`) rather than stateless JWTs, enabling instant server-side revocation.

**How it works:**
- Every protected endpoint checks `sessions` (expiry + revocation + idle timeout) and re-reads `profiles` on each request, so deactivations and role changes apply immediately.
- Verified by **455 backend pytest cases** and **39 frontend vitest cases** passing, plus all **15 system tests** (`ST-001`–`ST-015`).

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