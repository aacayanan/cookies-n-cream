# ICE TRACK Decision Log

> [!important] Living Document
> Append decisions as they are made. Each entry records the decision, rationale, approver,
> date, and the requirement/risk IDs it affects. This log exists since **2026-11-27**;
> earlier team decisions (Supabase, JavaScript, invitation model) live in
> `meeting-notes/9.17.md` and are referenced where relevant.

---

## DEC-002 — Permission matrix (admin/member) and record ownership

**Status:** Approved · **Date:** 2026-11-27 · **Approver:** aacayanan (team decision session)

### Framing clarification (material)

A **member is a customer organization**, not internal staff. ICE TRACK is a B2B
enterprise solution: *we are the supplier of ice cream and members buy from us.*
Consequences of this framing:

- Members must **not** see other organizations' records (competitive sensitivity).
  Record visibility is scoped per organization, not per individual user.
- Members do not manage "customers" in the CRM sense — their organization's
  customer record is created/maintained by the administrator.
- Cancellation/changes to orders go through **trouble tickets**, not direct edits.

### Permission matrix

| Resource       | Member (customer org)                                   | Admin (supplier staff)              |
| -------------- | ------------------------------------------------------- | ----------------------------------- |
| Customers      | Read only (own organization record)                     | Full CRUD + export/print            |
| Orders         | Create + read (own only)                                | Full CRUD + export/print (all)      |
| Inventory      | Read only (supplier availability)                       | Full CRUD                           |
| Shipments      | Read + update (own only; e.g. acknowledge/receipt)      | Full CRUD + tracking (all)          |
| Trouble tickets| Create + update (own only)                              | Full CRUD (all; assignment/status)  |
| Accounts       | Own profile only                                        | CRUD users, send invitations, roles |
| Metrics        | None (operational status on own dashboard only)         | Full (revenue/profits, GEN-007)     |

### Record sharing — DEC-002b

**Decision:** Ownership-restricted, **strict** interpretation: a member sees only
the records belonging to their own organization; the administrator sees everything.
Rationale (verbatim from decision session): *"A member is one organization … If
they wish to cancel an order then they can send in a ticket. Members can't see
other organization orders (competitor sake)."*

- Each business table carries an owning-organization reference (`created_by` /
  organization id) — schema migration required; see B1 scope.
- RLS policies (R-001) follow directly from this matrix: per-table policies for
  `admin` (unrestricted) and `member` (own-organization rows, permitted operations
  only).

**Affected requirements:** REQ-003, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010.
**Affected risks:** R-001 (unblocks RLS policy design). **Affected tickets:** B1, A1 follow-up role checks.

**Resulting acceptance criteria for B1:**
- [ ] Permission matrix above is enforced server-side (403 on forbidden operations, deny-by-default for unknown roles — matches UT-016/UT-017/UT-018).
- [ ] Every business table has an owning-organization column and queries filter member access to own rows only.
- [ ] ~~RLS policies written in a new timestamped migration encoding the matrix (R-001 mitigation).~~ Superseded by DEC-005: the backend is the only DB client and connects as table owner, so access control is enforced in the API layer (see Revision below).

### Revision — B1, 2026-12-01 (org-based model)

Decided in the B1 planning session with aacayanan; revises the framing
above without rewriting history:

- **Organizations are customer organizations**, and `admin` means **org
  admin** — the top of the hierarchy. There is **no platform/super admin**
  role in the app; the original matrix's "admin (supplier staff)" column is
  read as the org admin.
- The matrix is **org-scoped for both roles**: an admin sees and manages
  only their own organization's records, not every organization's.
- **Inventory is global supplier data**: every authenticated user can read
  it, and **any org's admin** may write it (the old "admin full CRUD"
  column).
- New tenancy layer: `organizations` table; `profiles.org_id`; `customers`,
  `orders`, `shipments`, `trouble_tickets` carry `org_id`
  (`order_items`/`shipment_events` scope via their parent FK).
- Enforcement is **API-layer only** (`login_required` profile checks +
  `require_role` decorator, deny-by-default, 403 on forbidden ops, profile
  re-read on every request so role changes/deactivation apply immediately).
  RLS stays dropped per DEC-005.
- **B1 also implements DEC-003's core** (invitation create/accept, 7-day
  single-use tokens stored hashed, signup → 410, dev seed for the first
  admin). The out-of-band org-provisioning link (create a new org + its
  first admin) is deferred to the enterprise ticket; dev bootstrap is the
  seed script.

---

## DEC-003 — Invitation flow replaces open signup

**Status:** Approved · **Date:** 2026-11-27 · **Approver:** aacayanan (team decision session)

**Decision:** Confirm the 2025-09-17 team decision (`meeting-notes/9.17.md`: *"Administrator
account will send out invite to members to create their own member accounts"*). The shipped
open self-service signup (`POST /api/signup`, pre-confirmed emails) is **removed** and replaced
by the invitation flow.

### Invitation lifecycle

1. **Generation** — Admin creates an invitation via `POST /api/invitations` (email + role).
   Admin-only (UT-019/UT-020).
2. **Redemption** — Invitee receives a single-use token link → `/accept-invite`; sets
   name + password; account is created with the role from the invitation (UT-022).
3. **Expiry** — Tokens expire after **7 days**. Expired tokens return a clear error and
   create no account (UT-023).
4. **Reuse** — Tokens are single-use; a used token is rejected (UT-023).
5. **Admin bootstrap** — The first administrator account is created by seed (migration /
   seed script), never through the invitation flow.

**Signup retirement:** `POST /api/signup` is removed (return **410 Gone**). Test rows
UT-033–UT-041 are retired from the plan; UT-019–UT-023 remain the coverage for this area.

**Affected requirements:** REQ-001 (scoped to invite-only onboarding), REQ-010 (invitation
administration), NB-001 (scope confirmed). **Affected risks:** R-004 → **Closed: build the
flow (option A)**; R-008 note becomes moot once signup is removed (email-confirmation
setting no longer affects onboarding).

**Resulting acceptance criteria:**
- [ ] `/api/signup` removed (410 Gone) and frontend signup page replaced by accept-invite.
- [ ] Invitation endpoints + expiry/reuse behavior implemented with UT-019–UT-023 passing.
- [ ] REQ-001 status updated; R-004 closed in notebook §9.

---

## DEC-004 — Idle session timeout (GEN-008)

**Status:** Approved · **Date:** 2026-11-27 · **Approver:** aacayanan (team decision session)

**Decision:**

- **Who configures:** The interval is set by the **administrator**. There will be an
  **easy admin-facing way to configure it** (an admin settings control), backed by an
  environment default so the system works out of the box.
- **Default interval:** **5 minutes** of inactivity.
- **What resets it:** Any **authenticated API request** resets the inactivity timer. The API
  is the source of truth; the frontend runs no parallel client timer.
- **Effect:** On expiry the next request returns **401 with a session-expired message**
  (matches UT-015) and the frontend redirects to `/login`.
- **Tabs:** All tabs share the same session/token and therefore **one timer** — activity in
  any tab keeps every tab alive. Logging out ends the session everywhere.

**Affected requirements:** REQ-002 (session handling), REQ-010 (admin settings surface), REQ-011, GEN-008.
**Affected tickets:** A2 acceptance criteria.

**Resulting acceptance criteria for A2:**
- [ ] Session tokens carry last-activity timestamps; 5 min (admin-configurable) of inactivity yields 401 + session-expired message.
- [ ] Every authenticated API request refreshes the timer.
- [ ] Frontend redirects to `/login` on 401 and shows the session-expired state.
- [ ] Admins can change the inactivity interval through an easy admin-facing control; the value persists and takes effect without redeploy.
- [ ] Cross-tab behavior documented (shared session, single timer).

---

## DEC-005 — Supabase → locally-hosted Postgres migration

**Status:** Approved · **Date:** 2026-12-01 · **Approver:** aacayanan (with Claude Code planning session)

**Decision:**

- The cloud Supabase project is paused and inaccessible; the team migrates off
  Supabase entirely onto **locally-hosted Postgres** (class project, runs
  locally only — no deployment intended).
- **Self-managed auth:** own `users` table with **bcrypt** password hashes;
  backend issues **opaque session tokens** stored in a `sessions` table
  (verified locally in `login_required` — no external auth service). Session
  revocation via logout is durable across backend restarts.
- **Data layer:** psycopg 3 with explicit SQL via the `backend/db/connection.py`
  seam (`query`/`transaction`); no ORM, no pool.
- **Schema** lives in `backend/db/init/01_schema.sql` (auto-applied by the
  Docker Compose `db` service); `profiles.id` now references `public.users`;
  the `on_auth_user_created` trigger is replaced by an in-transaction profile
  insert; RLS dropped (backend is the only client, connects as owner).
- **API contract preserved** — frontend unchanged: login/signup still return
  `{user, session: {access_token, expires_at, token_type}}`; `refresh_token`
  dropped (nothing on the frontend read it); `email_not_confirmed`/403 removed
  (no email confirmation locally).
- **Signup stays open for now.** DEC-003 (invitation flow replaces open
  signup) retires `POST /api/signup` in its own later ticket — now trivial
  with a local DB (invitations table + admin seed).

**Affected requirements:** REQ-002 (session handling), GEN-004 (token validation), GEN-007/008, DEC-003 sequencing.

---

## DEC-018 — C1 data model: customer addresses, product references, inventory ledger

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (with Claude Code planning session)

**Decision:**

- **Customer status** is a `customer_status` enum with the class values
  `preferred`, `ok`, `shaky` (ORD-002), stored lowercase to match every other
  enum in the schema; `frontend/src/lib/format.js` already carries the
  `ok → "OK"` display override. The column **defaults to `ok`**, not the
  enum's first value: under ORD-012 `preferred` has no order-size limit, so
  defaulting to it would silently grant unlimited order value, and `shaky`
  would penalise every new customer. (`ticket_priority` already sets a
  non-first default in this schema, so this is consistent style.)
- **Shipping and billing addresses live in a `customer_addresses` child
  table** with a `kind` discriminator (`shipping` / `billing`) and
  `unique (customer_id, kind)` — one of each per customer, and room for more
  addresses later. The customers table's single generic address block is
  backfilled as the shipping address and then dropped. This mirrors the
  frontend's nested `shippingAddress` / `billingAddress` objects and keeps
  the distinction explicit rather than by convention.
- **Hyphenated names need no schema change** (GEN-013). `customers.name` is
  free text and stores `"Mary-Jane Smith-Lee"` verbatim (notebook UT-026,
  "name stored unchanged"). No first/middle/last split is added — splitting
  would risk mangling hyphenated components — and no restrictive character
  check is added, since it could reject hyphenated or accented names. The
  requirement is enforced at the API layer in C2.
- **Flavors and container sizes are two global reference tables**,
  `product_flavors` and `container_sizes`, with `is_active` and `sort_order`
  so an administrator can maintain them (ORD-004) and retire a value without
  deleting it. `inventory_items` gains `flavor_id` and `container_size_id`.
  **No `cases` column, no unit-conversion column, no price-basis column and
  no `unique (flavor_id, container_size_id)` constraint** — DEC-006 is still
  open, and adding them would cement an undecided design.
- **Available versus committed stock** is a `quantity_committed` counter on
  `inventory_items` plus a stored generated `quantity_available` column
  (`quantity_on_hand - quantity_committed`), so available stock can never
  drift from the two counters. A counter rather than a derived sum, because
  C3's atomic reservation needs a lockable single-row predicate. Committed
  stock may not exceed on-hand; relaxing that for backorders is DEC-008,
  deliberately left undecided.
- **Every stock change is an `inventory_movements` row** — append-only, with
  the actor (`created_by`), the business time (`occurred_at`), a signed
  `quantity_delta` and a `disposition` (`shipped` / `defective` /
  `spoilage`). `movement_type` says what the operation was (`receipt` /
  `shipment` / `adjustment`); `disposition` says why the stock left; there is
  no redundancy between them. A `shipped` disposition requires an
  `order_id`, and that foreign key is `on delete restrict` so the
  "SHIPPED with order number" history cannot be deleted out from under
  itself.
- **`quantity_on_hand` is only ever changed by
  `apply_inventory_movement()`**, which adjusts the counter and appends the
  ledger row in one transaction; an opening balance is a receipt movement,
  not a direct write. `receive_planned_receipt()` performs the INV-005
  planned-to-actual conversion and refuses to convert a receipt twice.
  Removing stock is a movement; retiring a product from the catalogue is
  `is_active = false` plus `deactivated_at` / `deactivated_by`. Both keep
  their history.
- **Planned receipts** (`planned_receipts`) carry an `expected_date` and an
  `expected_quantity`, and flip to `received` with a recorded
  `received_quantity` and `received_at` when converted. The shortage ETA
  ORD-009 asks for is `min(expected_date)` over the planned receipts for an
  item.
- **The new inventory tables are global**, like `inventory_items`: they hold
  the supplier's stock pool, not one organization's records. The DEC-002
  revision makes inventory global supplier data — every authenticated user
  can read it, and any organization's admin may write it.
  `inventory_movements.order_id` deliberately crosses that boundary, so the
  API layer must scope it: a member sees only movements with no order, or
  whose order belongs to the caller's organization. `customer_addresses`
  carries no `org_id` either, but it is not global — it scopes through its
  parent `customers` row, like `order_items` and `shipment_events`.
- **Deferred, not forgotten:** the order-side shipping-address snapshot
  (C3, per GEN-030), the `inventory_reservations` table (C3, ORD-010),
  defect/spoilage ticket generation (C5, INV-009), and disposition summary
  reports (C6, INV-010). No ticket currently owns the inventory CRUD API and
  screens (INV-004) — C1 makes them possible but does not deliver them.

**Affected requirements:** REQ-005, REQ-006, REQ-007, ORD-002/003/004/009/012, INV-001/002/003/005/006/007/008, GEN-006/013/016.

**Affected tickets:** C1 (schema), C2 (customers), C3 (orders, reservations, address snapshot), C5 (defect/spoilage tickets), C6 (disposition summaries).

**Resulting acceptance criteria for C1:**
- [ ] The forward migration applies cleanly on top of the baseline migration.
- [ ] A customer holds distinct shipping and billing addresses and a `preferred` / `ok` / `shaky` status.
- [ ] An inventory change records which user made it and when, and preserves the history of removals.
- [ ] Available stock is distinguishable from stock committed to unfilled orders.
- [ ] A planned receipt has an expected date and can be converted to actual stock.
- [ ] The rollback restores the baseline schema.

---

## DEC-019 — Schema migration convention

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (with Claude Code planning session)

**Decision:**

- DEC-005 left the schema as a single `backend/db/init/01_schema.sql`,
  re-applied by wiping the volume, with no migration history and no way to
  roll back one change. C1 is the first schema change after that baseline, so
  it establishes the convention:
  - `backend/db/init/01_schema.sql` is the **baseline** and is not edited by
    later tickets.
  - Each schema change is a **forward migration**
    `backend/db/init/<NN>_<YYYYMMDD>_<slug>.sql`, applied in filename order.
  - Each forward migration has a **paired rollback**
    `backend/db/down/<same name>.down.sql`. Rollbacks live outside
    `backend/db/init/` on purpose — the Postgres image executes every
    top-level `*.sql` it finds in the init directory, so a rollback placed
    there would be run automatically on every fresh volume.
  - Forward migrations are wrapped in `begin; … commit;` and must apply
    cleanly to a database that already carries the baseline.
- **No migration runner and no version table.** The init hook fires only on
  an empty volume, so applying to an existing database is a documented
  manual step (`psql -f -` piped into the compose `db` container — no host
  `psql` required). A runner earns its keep when a second migration lands
  with real rollback pressure; if that happens, adopt one rather than
  extending the manual convention.
- **Verification is a dedicated harness**, `backend/db/verify/`, which
  applies the baseline and the migration to a scratch database inside the
  `db` container, runs SQL assertions for each acceptance criterion, applies
  the rollback and checks the baseline came back, then re-applies the
  migration and re-runs the assertions. It never touches the development
  database. The same assertions are exposed to pytest through
  `backend/tests/test_c1_schema.py`, which is skipped unless
  `TEST_DATABASE_URL` points at a throwaway database — the rest of the
  suite stays fully offline.

**Affected requirements:** DOC-005 (design docs — the schema is documented as a migration chain), DOC-006 (code + test artifacts — the verification harness), REQ-011 (data validation and error handling).

**Affected tickets:** C1 and every later schema-bearing ticket (C2–C6).

---

## DEC-020 — Customer name search wildcard syntax (GEN-014)

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (C2 planning session)

**Decision:** Customer search accepts a documented **glob** syntax, translated to a
parameterized SQL `ILIKE`:

- `*` matches any run of characters; `?` matches exactly one character.
- A term with no wildcard is treated as "contains" (wrapped in `%…%`).
- Literal `%`, `_` and `\` typed by the user are escaped, so they match verbatim.
- Matching is case-insensitive and runs across name, email, and phone.
- Syntax is shown in the Customers search box and documented here.

The audit brief reused the number "DEC-005" for this question, but the approved
DEC-005 is the Supabase→local-Postgres migration (`DECISIONS.md`); no wildcard
decision existed until now. The notebook's UT-028 (`search=Sm*` returns
"Smith-Lee" and "Smyth") is satisfied by this syntax; the C2 ticket's
`O%-Bri` example is expressed as `O*-Bri`.

**Affected requirements:** REQ-005, GEN-014. **Affected tickets:** C2.

---

## DEC-021 — C4 shipment data model, catalogue scoping and cost derivation

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (C4 planning session)

**Decision:** The shipment module's data model, recorded here because DEC-007,
DEC-009, DEC-010 and DEC-011 are still open and this ticket had to decide
enough to build. Where a decision here is an interim interpretation of an
open decision, that is said plainly.

### The catalogue

- **`regions` is global reference data** — geography, like `product_flavors`.
  Every role may read it; any organization's admin may write it.
- **`shipping_methods`, `shipping_vendors` and `shipping_rates` are
  org-scoped** (`org_id`). They are one organization's commercial
  arrangements, not supplier-wide data, so one organization must not be able
  to edit another's vendor list. This follows the DEC-002 org-scoped
  revision.
- **A vendor is authorized for a method when their `shipping_type` agrees**
  and a `shipping_rates` row names that vendor, method and region. The rate
  row *is* the authorization record; a rate whose `effective_from` is in the
  future is not offered yet.
- **`vendor_rating` is a separate enum** (`preferred`, `ok`, `poor`) from
  `customer_status` (`preferred`, `ok`, `shaky`), because SHP-006 says the
  vendor rating is distinct from the customer status and sharing one type
  would let the two vocabularies drift into each other.

### The shipment

- **Boxes carry the shipping method** (`shipment_boxes.shipping_method_id`),
  which is SHP-003: a shipment may mix methods and carriers, so the method
  belongs to the box rather than to the order.
- **Full-versus-partial fulfillment is derived, not stored.** The shipped
  quantity per order line is `sum(shipment_box_items.quantity)`; a shipment
  partially fulfills its order when that is less than `order_items.quantity`.
  A stored flag would go stale as further boxes are added.
- **The destination is snapshotted onto the shipment.** The shipped address
  is frozen, so a later edit to the customer master cannot rewrite where the
  goods went. GEN-030 goes further and refuses the edit outright — see
  DEC-022.
- **Tracking-number uniqueness becomes `(org_id, tracking_number)`.** The
  baseline made it global, which under the org-scoped revision would let one
  organization block another's carrier tracking number.
- **A reshipment points at its original** via
  `shipments.reshipment_of_shipment_id`, so the lineage is traceable from
  either end.

### Cost

- **A shipping cost is always derived from the active rate.** A
  client-supplied cost is ignored, the same rule C3 applies to order totals.
  `shipment_boxes.shipping_cost` is the rate for that box;
  `shipments.shipping_cost` is their sum. This is the figure ORD-014 will
  bill when an order is modified or cancelled after shipment — the billing
  itself is C3's, and **ORD-014 is deferred to C3**.

### Retention

- **Retention is a `BEFORE DELETE` trigger on `shipments`.** A shipment
  cannot be deleted until 30 days past the **later** of full delivery and
  receipt of payment; if either is missing, the milestone has not occurred
  and the row is held. The trigger uses a custom SQLSTATE (`ICE01`) so the
  API can answer with an honest 409 rather than a 500.
- **The guard applies to the order cascade too.** `shipments.order_id` is
  `ON DELETE CASCADE`, so deleting an order would erase the shipments with
  it; the guard refuses that teardown while a shipment is still retained.
- **`payment_received_at` is C4-owned for now.** ORD-015 (payment dates)
  belongs to C3, and C3 will populate this column when it records an order
  payment. The milestone is the greater of `delivered_at` and
  `payment_received_at`. DEC-009 (invoice due dates, payment allocations,
  partial-payment balances) stays open; the retention rule does not depend on
  it.

### The narrow order endpoint

- **`GET /api/orders` is a read-only enabler, not the order module.** It
  exists so the shipment create form can pick an order and the lines it may
  ship. It has no create, update, reservation, total or status logic. C3
  owns all of that and will widen this route.

**Affected requirements:** REQ-008, SHP-002–SHP-011, GEN-030. **Affected
tickets:** C4, and C3 for the reservation consumption and ORD-014 billing it
consumes.

---

## DEC-022 — Shipment roles, status transitions and the address freeze

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (C4 planning session)

**Decision:** DEC-002 gives a member "read + update" on shipments, with the
example "acknowledge/receipt", and DEC-010 (valid status transitions) is still
open. C4 needs a concrete rule, so this records one.

- **A member may read their organization's shipments and acknowledge them**:
  they may set `delivered` or `delayed` and append a note to the activity
  history. They may not create shipments, record loss or damage, or write
  the catalogue.
- **An admin may do everything**, scoped to their own organization.
- **The status transitions are:** `pending → packed → shipped → in_transit →
  delivered`, with `delayed` reachable from `shipped` and `in_transit` and
  returning to `in_transit`; `cancelled` is reachable from `pending` and
  `packed`; `delivered` and `cancelled` are terminal. An invalid transition
  is a 400 that names the allowed next statuses.
- **A customer shipping address cannot change once the customer has a
  shipment** (GEN-030). The refusal is a 409. The billing-address change and
  every non-address edit — name, phone, notes, status — stay allowed: the
  requirement is about the shipped destination, not about freezing the
  customer record.
- **Each lost or damaged box generates one trouble ticket** (SHP-009), linked
  back to the record. C5 formalizes the ticket's fields and lifecycle and may
  consolidate the tickets; the persistence path exists now so the problem is
  not lost in the meantime.

**Affected requirements:** REQ-003, REQ-008, SHP-001, SHP-009, GEN-030.
**Affected tickets:** C4, and C5 for the ticket lifecycle.

**Still open:** DEC-010 (the transition table above is C4's interpretation
and may be revised once DEC-010 is decided).

---

## DEC-023 — C3 order lifecycle, reservations, limits and roles

**Status:** Approved · **Date:** 2026-12-02 · **Approver:** aacayanan (C3 planning session)

**Decision:** C3 needs concrete rules that DEC-006/008/009/010 leave open. This
records the interim interpretation, in the same spirit as DEC-021/022.

### Order lifecycle

- **Order status stays the baseline enum** (`pending`, `processing`,
  `ready_to_ship`, `shipped`, `delivered`, `cancelled`). A created order is
  `processing` because its stock is reserved. Cancelling sets `cancelled`.
- **Full-vs-partial shipment and `shipped`/`delivered` are derived for display**
  from `shipment_box_items.quantity` against `order_items.quantity`; no
  `partially_shipped` value is stored and no second transition table is added.
  Shipment transitions remain in `backend/shipment_logic.py` (DEC-022).
- **Order status does not drive shipment status.** The two are independent:
  shipments follow their own table, orders display shipment progress.

### Reservations (ORD-008/009/010)

- **`inventory_reservations` is the auditable per-line record**; the atomic
  lockable counter remains `inventory_items.quantity_committed`. A reservation
  row carries the reserved quantity and how much a shipment has consumed.
- **The reservation predicate is the conditional UPDATE** documented in the C1
  schema: `... set quantity_committed = quantity_committed + :n where id = :id
  and quantity_on_hand - quantity_committed >= :n`. Postgres re-evaluates it
  after the row lock, so two concurrent reservations cannot both take the same
  available stock.
- **No backorders (DEC-008 open):** an order reserves its full requested
  quantity or is rejected. A shortage response carries the available quantity
  and `min(planned_receipts.expected_date)` for the item (ORD-009).
- **A partial shipment consumes only the shipped quantity**; the unshipped
  balance stays committed. A cancellation releases the remaining reserved
  quantity and restores the counter (GEN-031/032).

### Totals and limits (ORD-006/012)

- **Line price is the server-side `inventory_items.unit_price`.** A
  client-supplied line cost, subtotal, shipping cost or total is ignored.
- **Shipping is 0 at order entry.** It becomes the sum of
  `shipments.shipping_cost` once C4 creates a shipment, matching DEC-021's
  rate-derived rule. The order total is `subtotal + shipping`.
- **The status limit applies to the order total:** `preferred` unlimited,
  `ok` ≤ $3,000, `shaky` ≤ $500 (ORD-012). At entry shipping is 0, so the limit
  is checked against the line subtotal; a later shipment adds the incurred
  shipping to the displayed total.

### Payments (ORD-015)

- **`order_payments` records the date(s) and amount(s)** (DEC-009's accounting
  detail stays open). The latest date mirrors to `orders.payment_received_at`
  and every shipment on the order, so C4's retention trigger has its milestone.

### Roles (DEC-002)

- **Members create and read their own organization's orders; modify, cancel and
  payment recording are admin-only.** Cancellation by a member goes through a
  trouble ticket, as DEC-002 frames it.
- **The shortage ticket is user-requested, not automatic** (ORD-011). C3 writes
  the persistence row; C5 owns the ticket lifecycle.

**Affected requirements:** ORD-003/005/006/008–012/015, GEN-028/031/032.
**Affected tickets:** C3, and C4 for the reservation consumption and ORD-014
billing it consumes.

**Still open:** DEC-006 (units/price basis), DEC-008 (backorders), DEC-009
(invoice due dates/allocations), DEC-010 (order status transitions).

---

## Cross-references

| Decision | Blocks | Resolves |
|---|---|---|
| DEC-002 / DEC-002b | B1, A1 role checks | R-001 design path |
| DEC-003 | B1 auth scope, NB-001 | R-004 |
| DEC-004 | A2, REQ-010 admin settings surface | UT-015 alignment |
| DEC-005 | local Postgres baseline, C1 migration | Supabase unavailability |
| DEC-018 | C2, C3, C5, C6 data models | ORD-002/003/004, INV-001–008 |
| DEC-019 | C1+ schema changes, migration verification | No migration/rollback convention existed |
| DEC-020 | C2 customer search | GEN-014 wildcard syntax (audit-brief DEC-005 collision) |
| DEC-021 | C3 reservation consumption, C5 ticket model, C6 reports | SHP-002–SHP-011 model, DEC-007/009/011 interim |
| DEC-022 | C5 ticket triggers | DEC-002 shipment row, DEC-010 interim |
| DEC-023 | C3 order lifecycle, reservations, limits, payments | ORD-003/005/006/008–012/015, GEN-028/031/032 |
