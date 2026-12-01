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

## Cross-references

| Decision | Blocks | Resolves |
|---|---|---|
| DEC-002 / DEC-002b | B1, A1 role checks | R-001 design path |
| DEC-003 | B1 auth scope, NB-001 | R-004 |
| DEC-004 | A2, REQ-010 admin settings surface | UT-015 alignment |
