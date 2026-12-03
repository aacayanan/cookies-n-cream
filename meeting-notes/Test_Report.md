# ICE TRACK — Test Report

| Field            | Value                                                       |
| ---------------- | ----------------------------------------------------------- |
| Project          | ICE TRACK — automated tracking system for Ice Cream Company |
| Team             | Cookies and Cream                                           |
| Build under test | `main` at `03eb5ec` (PR #50 merged)                         |
| Test period      | 09/10/26 – 12/03/26                                         |
| Report date      | 12/03/26                                                    |
| Prepared by      | Aaron Cayanan (system test author and executor)             |
| Reviewed by      | Patricia Alfonso (Test Manager)                             |
| Status           | Final — issued with the Final Project Notebook              |
| Source record    | `meeting-notes/Project_Notebook.md`, sections 8, 9 and 10   |

---

## 1. Executive Summary

ICE TRACK was tested at three levels — unit, integration and system — against the 85 requirement IDs transcribed from the client's requirements document. The build is functionally sound where it is implemented: authentication, authorization, customer management, order entry, inventory read/removal, shipment tracking by status, trouble tickets and reporting all work end-to-end against a live Postgres database, and the transactional core (stock reservation, retention, migration rollback) survived concurrency and schema round-trip testing.

**The build does not meet all 85 requirements.** Final coverage is **44 met, 41 partial, 0 wholly missing**. No requirement is absent, but two functional areas are incomplete in ways that matter to the client:

1. **Inventory Management cannot be operated.** Stock can be read, reserved and removed, and removals produce dispositions and tickets, but there is no way to create or retire an item, add stock, receive a planned shipment, or inspect the movement log through the application. After the demo seed, stock can only decrease. This is Priority 1 / Severity 1 (R-012).
2. **Shipment Tracking does not record when a shipment shipped or was delivered.** `shipped_at` and `delivered_at` exist and are displayed but no API path writes them, which also empties the shipped-date search, the "Shipped" report column, and the ready-to-ship report. One route can also bypass the status-transition rules. This is Priority 1 / Severity 1 (R-014).

A third High-priority gap (R-013) leaves the flavour and container-size catalogues read-only, so an administrator cannot maintain the lists the order and inventory screens depend on.

### Results at a glance

| Measure | Result |
| --- | --- |
| Requirements met / partial / missing | 44 / 41 / 0 of 85 |
| System tests | 15 executed — 6 Pass, 9 Partial, 0 unrecorded Fail |
| Integration tests | 29 recorded — 29 Pass after fixes (2 failed as predicted before their fixes) |
| Backend automated suite | 455 passed, 7 skipped (real-Postgres modules) |
| Frontend automated suite | 39 passed across 8 files |
| Static analysis / build | ESLint clean; production build succeeded (one 530 kB chunk advisory) |
| Live API smoke | 17 read/report endpoints 200 in 11–54 ms; health 4 ms |
| Negative security paths | 401 / 401 / 403 / 401 as expected |
| Defects found in testing and closed | 7 |
| Defects/gaps open at delivery | 10 software or requirement, 1 deliverable |
| Priority 1 defects open | 3 software (R-012, R-013, R-014) plus 1 deliverable risk (R-021) |

### Release recommendation

**Conditional release — approved as the semester's "initial tracking capability", not as a complete implementation of the four business areas.**

- Authentication, customers, orders, trouble tickets, dashboard and reporting are fit for demonstration and pilot use.
- Inventory Management and Shipment Tracking must not be presented as complete: there is no inventory maintenance path, and shipment tracking is status-only, not date-complete.
- **If acceptance requires every functional area to be operable without direct SQL, the recommendation is DO NOT RELEASE** until R-012 and R-014 are closed. Both are additive work on a data model that already supports them; neither requires redesign.
- Conditions of release are listed in §7.4; the actions needed for full acceptance are in §8.

---

## 2. Scope and Objectives

### 2.1 Objective

Verify ICE TRACK against the client's requirements at the system level — a running React SPA, Flask REST API and PostgreSQL database — and record every clause that cannot be satisfied so that a partial requirement remains visible rather than being reported as a pass.

### 2.2 In scope

- The four client business areas: Order Entry, Inventory Management, Shipment Tracking, Trouble Ticket Management.
- The general requirements: authentication, roles and privileges, idle timeout, single entry of information, validation, names and wildcards, data structure, printing and preview, help, navigation, error handling, cancellation, transaction labelling.
- Non-functional checks that can be executed locally: migration apply and rollback, reservation concurrency, retention enforcement, API latency on the demo dataset, role enforcement, and error-status mapping.
- The delivered local environment: Docker Compose Postgres 17, Flask on host port 5000, Vite on 5173, seeded demo dataset.

### 2.3 Out of scope or not executed

| Area | Status | Why |
| --- | --- | --- |
| Load and multi-user performance | Not executed | No timing middleware or load harness (R-019) |
| 5-second commit target (GEN-002) | Not executed | Cannot be measured without instrumentation; read-path latency was measured instead |
| Windows environment and non-Chromium browsers | Not executed | Testing was performed on macOS with Chromium-based browsers |
| Multi-user concurrent UI sessions | Not executed | Single tester on one machine; concurrency was proven at the database tier only |
| Physical printing | Not executed | Browser print preview was inspected; no printer output was verified |
| Excel round-trip | Partially executed | CSV export was opened in a spreadsheet; no import back into the system is supported or required |
| Accessibility | Not executed | Not a stated requirement for this deliverable |
| Penetration testing | Not executed | Security was checked at the authorization boundary, not adversarially |
| Independent system test | Not received | No external tester's report exists (R-021); §10.d of the notebook records the team's own execution |

### 2.4 Test levels

| Level | What it proves | Environment | Cases |
| --- | --- | --- | --- |
| Unit | One route or pure helper in isolation, with the DB seam mocked | `backend/tests/` offline pytest; `frontend` vitest | 455 backend + 39 frontend |
| Integration | Two or more real layers together (API to Postgres, migrations to schema, React to API) | Compose `db`, real API, browser | IT-001–IT-029 |
| System | The delivered requirement set through the public API and browser | Full stack, demo seed | ST-001–ST-015 |
| Tool qualification | The test harness detects real defects and cannot damage dev data | Scratch database in Compose | TT-001–TT-003 |

---

## 3. Test Plan

### 3.1 Environment and entry criteria

| Item | Value |
| --- | --- |
| Build | `main` at `03eb5ec`, 12/03/26 |
| Database | `postgres:17-alpine` via Docker Compose; ten forward migrations; 32 tables, 13 enums, 81 foreign keys, 134 indexes |
| Backend | Flask (single process), host port 5000 |
| Frontend | Vite dev server, host port 5173 |
| API base URL | `http://192.168.64.2:5000` — macOS AirPlay owns `127.0.0.1:5000` on the test host; the LAN address is the documented workaround (R-019) |
| Dataset | Demo seed (`make demo`): 3 organizations, 12 staff accounts, 32 customers, 230 orders, 218 shipments, 73 tickets, 24 inventory items, shipping catalogue |
| Accounts | `admin@dev.local` / `dev-admin-123` (admin); `member@dev.local` / `dev-member-123` (member) |
| Tools | pytest 9, vitest 5, ESLint 10, `curl` and Python `urllib`, browser print preview, `verify_c1_schema.sh`, `test_c3_concurrency.py` |
| Entry criteria | Migrations applied; `/api/health` returns 200; demo login succeeds; backend suite green |
| Exit criteria | Every planned case executed; every failure recorded against a risk or defect ID; no untriaged Severity 1 defect |

### 3.2 Strategy by requirement area

| Requirement area | Method | Cases |
| --- | --- | --- |
| Authentication, roles, invitations | Bad credentials, tokenless calls, member-admin attempts, logout revocation, invitation lifecycle | ST-001, ST-011; UT-012–UT-023; IT-002–IT-006 |
| Dashboard and navigation | Counts compared with the seeded dataset; one-call payload | ST-003 |
| Customers | CRUD, hyphenated names, `*`/`?` glob search, address freeze after shipment | ST-004; UT-024–UT-029, UT-048–UT-052, UT-066–UT-068 |
| Orders | Server totals, availability and ETA, status limits, reservation, cancellation, payments, invoices | ST-005; UT-030–UT-032, UT-072–UT-083; IT-020, IT-026 |
| Inventory | Read, committed vs available, removal, disposition, ticket generation, reports | ST-006; UT-033–UT-036; IT-009–IT-011, IT-027 |
| Shipments | Filters, detail, boxes, catalogue, loss/damage, reshipment, retention, three reports | ST-007, ST-008; UT-053–UT-071; IT-013–IT-018, IT-028 |
| Trouble tickets | Lifecycle, six query filters, problem guide, three reports, CSV export | ST-009, ST-010; IT-021–IT-025 |
| Validation and usability | Messages, help, F4 value lists, printed output | ST-012, ST-013; UT-001–UT-011, UT-025, UT-027 |
| Security and integrity | 401/403/404/409/503 mapping, org scoping, retention trigger, concurrent reservation | ST-001, ST-014, ST-015; UT-042–UT-052, UT-063, IT-017, IT-020 |
| Performance | Read-path latency recorded; commit target not instrumented | ST-003 and the live smoke (partial only) |

### 3.3 Test data

The demo seed is dated across a six-month window and is reproducible with `make demo`. System tests are deliberately read-mostly: mutating flows were exercised by integration and unit tests, and system-test writes were limited to records created for the test or throwaway databases. The only test data created in the live database were records the test explicitly created and did not depend on afterward.

### 3.4 Roles

| Person | Test responsibility |
| --- | --- |
| Patricia Alfonso | Test Manager; test plan; UT-084–UT-092 (order and shipment logic) |
| Aaron Cayanan | System-test author and executor; environment; schema harness; live API checks |
| Nicolaus Reyasbautista | Manual end-to-end integration testing for trouble tickets (IT-021–IT-029) |
| Matthew Guiao | Design and UI review input for print and help checks |
| Alex Ivaniuk | Requirements traceability used to build the 85-ID matrix |
| Marco Munoz | Configuration and repository checks supporting the build under test |

No independent test organization participated. That limitation is recorded as R-021 and is revisited in §7.3.

### 3.5 Execution timeline

| Date | Activity | Result |
| --- | --- | --- |
| 10/29/26 | First unit and integration execution (32 pytest; IT-001–IT-006) | 32 passed; IT-005 and IT-006 failed exactly as predicted |
| 11/22/26 | Data-endpoint authentication and inventory-table fix (45 pytest) | 45 passed; defects fixed |
| 12/01/26 | Migration to local Postgres (55 pytest) | 55 passed |
| 12/01/26 | RBAC, organization tenancy and invitations (71 pytest) | 71 passed |
| 12/02/26 | Schema expansion, customers, shipments and orders | Suite grew 71 → 105 → 218 → 291 passed with real-Postgres checks skipped |
| 12/03/26 | Final system test, full suites, live smoke | 455 passed / 7 skipped; 39 frontend passed; 15 ST cases executed |

---

## 4. Test Results

Result definitions used throughout: **Pass** — every clause of the case met. **Partial** — the core behavior works and a named clause fails; the case is recorded as partial rather than passing. **Fail** — an executed case produced an unexpected result not covered by a known gap. No system test was recorded as Fail.

### 4.1 Summary by level

| Level | Cases executed | Pass | Partial | Fail | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| Backend unit/integration | 455 | 455 | — | 0 | 7 real-Postgres tests skipped in the default run; run separately |
| Frontend unit | 39 | 39 | — | 0 | Pure helpers only; no page-level rendering tests |
| Integration (IT) | 29 | 29 | — | 0 | Final status; 2 cases failed as predicted on first execution and passed after their fixes |
| System (ST) | 15 | 6 | 9 | 0 | Every partial has a named clause and a risk ID |
| Test tool (TT) | 3 | 3 | — | 0 | Harness detected two genuine defects |

### 4.2 Automated suite progression

| Milestone | Backend | Frontend | Outcome |
| --- | ---: | ---: | --- |
| Initial auth API | 32 passed | — | Baseline suite |
| A1 data-endpoint authentication | 45 passed | — | Endpoint protection added |
| Local Postgres migration | 55 passed | — | Suite rewritten against the DB seam |
| B1 RBAC and invitations | 71 passed | — | Role and invitation coverage |
| C1 schema expansion | 71 passed, 1 skipped | — | Real-Postgres schema module added |
| C2 customers | 105 passed, 1 skipped | — | Customer CRUD and search |
| C4 shipments | 218 passed, 2 skipped | — | Shipment, catalogue and report coverage |
| C3 orders | 291 passed, 4 skipped | — | Orders, reservations, billing, concurrency |
| Final (C5/C6 and delivery) | **455 passed, 7 skipped** | **39 passed (8 files)** | 2.27 s offline; lint clean; build succeeds |

The seven skipped tests are the modules that require `TEST_DATABASE_URL`. They were executed separately through the schema harness and the concurrency test, which is why ST-014 still passes.

### 4.3 Integration results

| Group | Cases | Scope | Outcome |
| --- | --- | --- | --- |
| Authentication and UI flow | IT-001–IT-004 | Signup, login, stored session, route guard | 4 Pass |
| Inventory read and API authentication | IT-005, IT-006 | Real-schema read; tokenless request | Both failed as predicted, then were fixed and verified live |
| C1 schema | IT-007–IT-012 | Migration apply, addresses, ledger, availability, planned receipts, rollback | 6 Pass |
| C4 schema | IT-013–IT-018 | Shipment tables, catalogue scoping, loss/damage ticket, retention, rollback | 6 Pass |
| C3 schema and concurrency | IT-019–IT-020 | Order migration and rollback; two simultaneous reservations | 2 Pass |
| Trouble-ticket manual end-to-end | IT-021–IT-029 | Lifecycle, query, problem guide, cross-module tickets, restart persistence | 9 Pass |

Notable integration evidence:

- **Migration round trip.** Each forward migration applies on a scratch database, the paired rollback restores the prior shape, and the migration re-applies cleanly (IT-007, IT-012, IT-018, IT-019).
- **Retention.** Every delete inside the 30-day window after the later of delivery and payment raises SQLSTATE `ICE01`; a delete 40 days past the milestone succeeds (IT-017).
- **Concurrency.** Two simultaneous 7-unit reservations against 10 available: exactly one succeeds, leaving 7 committed and 3 available (IT-020).
- **Cross-module tickets.** Inventory spoilage, shipment damage and order shortage each generate a linked ticket automatically (IT-026, IT-027, IT-028).

### 4.4 System test results

| Test ID | Area | Requirement(s) | Result | Defect/risk | Basis |
| --- | --- | --- | --- | --- | --- |
| ST-001 | Authentication, authorization, logout | REQ-002, REQ-003; GEN-004/005/007 | **Pass** | — | Health 200; tokenless 401; bad password 401; member admin-op 403; member read 200; logout 204 then token 401 |
| ST-002 | Session expiry and idle timeout | REQ-002; GEN-007/008 | **Partial** | R-018 | Timeout, redirect and server enforcement pass; interval is environment-controlled only |
| ST-003 | Dashboard aggregates | REQ-004, REQ-010; NB-002 | **Pass** | — | One call, 46 ms, all seven response groups present and consistent with the seed |
| ST-004 | Customer master, names, search, address freeze | REQ-005; ORD-002; GEN-013/014/030 | **Pass** | — | 32 customers; glob filters consistent; hyphenated names verbatim; shipped-address change 409 |
| ST-005 | Order totals, availability, limits, shortage | REQ-006; ORD-001/005/006/008–012 | **Pass** | — | Server recomputes totals; limits enforced; shortage returns available quantity and ETA; shortage ticket created |
| ST-006 | Inventory tracking and dispositions | REQ-007; INV-001–INV-010 | **Partial** | R-012, R-013 | Read, removal, disposition and report pass; committed stock not displayed; no create, retire or receipt route |
| ST-007 | Shipment query and detail | REQ-008; SHP-001–SHP-007 | **Partial** | R-014 | List, detail, status and city filters pass; shipped-date filter matches nothing because `shipped_at` is never written |
| ST-008 | Loss/damage, reshipment, retention | REQ-008; SHP-008–SHP-011 | **Partial** | R-015 | Loss/damage and ticket pass; retention passes; reshipment has no user control |
| ST-009 | Ticket lifecycle and query | REQ-009; TKT-001–TKT-009 | **Pass** | — | 73 tickets; six filters consistent; reporter distinction and lifecycle verified |
| ST-010 | Ticket reports and CSV export | REQ-009; TKT-010–TKT-013 | **Partial** | R-020 | Three reports and BOM/CRLF CSV pass; no grouping by date reported or date closed |
| ST-011 | Invitations, roles, account administration | REQ-001, REQ-003, REQ-010; GEN-005 | **Partial** | REQ-010 gap (no risk ID) | Invitation flow and member 403 pass; no deactivate or role-change controls |
| ST-012 | Help, value lists, validation settings | REQ-011; GEN-011/012/019–022 | **Partial** | R-017 | Help read/edit, F4 value list and settings pass; several screens have no help; field help is partial |
| ST-013 | Print and preview | REQ-011; GEN-017/018 | **Partial** | R-017 | Covered screens print with headers and filtered subsets; not every display has a print control |
| ST-014 | Migration, rollback, concurrency | REQ-006, REQ-008, REQ-011; ORD-010 | **Pass** | — | Harness and two-thread reservation pass; full suite green |
| ST-015 | Transaction labelling | GEN-006 | **Partial** | R-020 | Actor/time present on core records; missing on `order_items`, `shipment_box_items`, `ticket_status_history` |

**Totals: 6 Pass, 9 Partial, 0 unrecorded Fail.** The nine partials are the same gaps recorded in the risk register; none is an unexpected defect discovered late.

### 4.5 Non-functional and build results

| Check | Result | Assessment |
| --- | --- | --- |
| Read-path latency | 17 endpoints 200 in 11–54 ms; dashboard 46 ms; health 4 ms | Well inside 5 s on demo scale, but this measures reads, not a committed transaction |
| Commit latency (GEN-002) | Not measured | No instrumentation, no timing boundary defined (R-019) |
| Concurrent reservation | Exactly one of two competing reservations wins | Strong evidence for the reservation design |
| Migration and rollback | Apply, assert, roll back, re-apply, assert | Repeatable |
| Retention | Trigger refuses deletion inside the window with `ICE01` | Correct |
| Negative authorization | 401 tokenless, 401 bad password, 403 member admin-op, 401 reused token | Correct |
| Static analysis | ESLint 0 errors, 0 warnings | Clean |
| Production build | Succeeded; one 530 kB chunk advisory | Acceptable; advisory only |
| Browser compatibility | Chromium-based browsers only | Windows and other engines untested |

### 4.6 Cases planned but not executed

GEN-002 (5-second commit) and GEN-003 (multi-user LAN) have no executable evidence; the plan marks them "not executed — no instrumentation". The load, Windows, cross-browser, accessibility and independent-test activities listed in §2.3 are likewise unexecuted. These omissions are release factors in their own right and are discussed in §7.3.

---

## 5. Test Findings

**F-01 — The transactional core is the strongest part of the system.** Server-computed totals, atomic conditional reservations, reservation consumption on shipment, post-shipment billing and the retention trigger all behaved correctly under test, including two concurrent reservations against the same stock. Evidence: IT-020, UT-072–UT-083, UT-088, UT-091, ST-014.

**F-02 — Authorization holds at the API boundary.** Every data route rejects anonymous calls; member attempts at admin operations return 403 with nothing written; deactivated accounts are refused; organization scoping is applied to customer, order, shipment and ticket queries. Evidence: ST-001, ST-011, UT-016–UT-023, UT-048, UT-069, UT-080.

**F-03 — Coverage is broad but not complete.** 44 of 85 requirement IDs are fully met and 41 are partial. The partials cluster in three places: inventory maintenance, two shipment lifecycle timestamps, and presentation completeness (print, help, invoice, messages). No requirement is wholly missing.

**F-04 — The inventory data model is substantially ahead of the inventory application.** The schema supports items, committed and available stock, planned receipts, an append-only movement ledger and dispositions, and the harness proves all of it works. The application exposes only read and removal. The gap is an API and UI layer, not a design flaw.

**F-05 — A test-design weakness hid the shipment-timestamp defect.** Shipment fixtures pre-populate `shipped_at` and `delivered_at`, so the suite never exercised the path that should write them. The defect was found by system-test inspection, not by the automated suite. This is a lesson in fixture fidelity: test data must be produced by the code under test, not injected around it.

**F-06 — Transition rules are enforced in one route and bypassed in another.** `PUT /api/shipments/<id>` applies the allowed-transition table; `POST /api/shipments/<id>/events` writes status directly, so an administrator can move a shipment from packed to delivered without passing through the table. Two write paths for the same field with different rules is a structural inconsistency.

**F-07 — Two required shipment reports cannot produce their stated content.** The ready-to-ship report filters an order status that no real order reaches, and the shipped-not-delivered report has no shipped date to display. The report endpoints return 200, which is why status-code-only testing would have called them healthy.

**F-08 — Reporting and export are otherwise solid.** The outstanding-invoice report, shipment reports, ticket reports and CSV export all return correct shapes; the CSV carries a UTF-8 BOM, CRLF line endings and a formula-injection guard. The gaps are grouping options and actor columns, not correctness.

**F-09 — Error handling is honest and consistent.** 400 for validation, 401 for unauthenticated, 403 for forbidden, 404 for unknown records, 409 for conflicts and retention holds, 410 for retired signup and used invitations, 503 for an unreachable database. No stack traces or internal messages leaked in any negative case tested.

**F-10 — Performance is good but unproven against the requirement.** Read endpoints answer in tens of milliseconds on demo-scale data. The requirement is five seconds for a committed transaction; no such measurement exists, no timing middleware exists, and no load test was run. The current evidence cannot confirm or refute GEN-002.

**F-11 — The frontend test suite is thin.** 39 vitest cases cover session helpers, chart helpers, help content and value lists. There are no page-level or form-level tests, so UI regressions — including print and help coverage — depend on manual browser inspection.

**F-12 — Results are reproducible but not automated.** The demo seed and schema harness make the environment reproducible, but no CI pipeline runs the suites; every execution in this report was run manually and date-stamped. This is acceptable for the semester deliverable and insufficient for ongoing work.

**F-13 — Verification independence was not achieved.** The course template asks for a report from a team that independently tested the system. None was received, so the results here are the team's own. That is disclosed in notebook §10.d and tracked as R-021; it lowers confidence in the results rather than invalidating them.

**F-14 — One requirement gap has no risk record.** Account administration (deactivate and role change, REQ-010) is recorded as a Partial in the requirements section and in ST-011, but has no risk ID in the register. It should be entered as R-022 so it is tracked like the other gaps.

---

## 6. Defects

Defect IDs in this report are local to the report for readability. The authoritative record is the risk register in notebook §9; the cross-reference is given for every open item.

### 6.1 Severity scale

| Level | Definition | Release effect |
| --- | --- | --- |
| Severity 1 | Data exposure, data corruption, or a core workflow unusable with no acceptable workaround | Blocks release of the affected area |
| Severity 2 | Requirement divergence or deliverable risk; workaround exists or the clause can be deferred explicitly | Conditional release with a documented limitation |
| Severity 3 | Functional gap with a reasonable workaround | Does not block release |
| Severity 4 | Cosmetic or configuration issue | Does not block release |

### 6.2 Defects found during testing and closed

| ID | Found in | Description | Impact when found | Resolution | Verified by |
| --- | --- | --- | --- | --- | --- |
| DEF-01 | IT-005, 10/29 | `GET /api/inventory` returned 500: the query named table `Inventory`; the schema defines `inventory_items` | Inventory read completely unusable | Query corrected; unit test asserts the table name (commit `61f872e`, 11/22) | UT-044; live read 200 as both roles, 12/01 |
| DEF-02 | IT-006 API half, 10/29 | Data endpoints accepted requests with no token; CORS was open to any origin | Any caller could read records once endpoints held data | Local session authentication on all data routes, `require_role`, CORS allowlist (B1, 12/01) | ST-001; live 401/403 matrix, 12/03 |
| DEF-03 | Schema harness TT-001, C1 | Opening stock was written straight to `quantity_on_hand`, so the movement ledger and the counter disagreed | Stock history and on-hand could diverge silently | Opening balance written as a `receipt` movement through the ledger function | IT-009; counter equals ledger sum |
| DEF-04 | Schema harness TT-001, C1 | The deactivation check was inverted, so rollback followed by re-apply failed | Migration rollback was not repeatable | Check corrected; round trip asserted by the harness | IT-012 |
| DEF-05 | Live walkthrough, C3, 12/02 | Shipment creation failed for orders that had no C3 reservation ("Unable to create shipment") | Shipment creation unavailable for pre-C3 orders | Reservation consumption made conditional; physical movement written through `apply_inventory_movement` | UT-083 regression; live partial-shipment check |
| DEF-06 | Signup testing, 10/29 | Hosted auth required email confirmation while the local configuration disabled it | Signup appeared broken for new users | Supabase removed; self-managed authentication (DEC-005) | ST-011; full suite |
| DEF-07 | Live testing, 10/29 | Accounts created before the admin-API change were unconfirmed and could not sign in | Two accounts unusable | Hosted project abandoned; fresh local schema | Migration verification; live login |

### 6.3 Defects and gaps open at delivery

| ID | Risk | Found in | Description | Requirement(s) | Priority | Release effect |
| --- | --- | --- | --- | --- | --- | --- |
| DEF-08 | R-012 | ST-006 | No inventory write surface: cannot create or retire an item, add stock, convert a planned receipt, display committed stock, or inspect the movement log | INV-002–INV-008 | High (Severity 1) | Blocks the Inventory Management area |
| DEF-09 | R-014 | ST-007 | `shipped_at`/`delivered_at` never written; event route bypasses the transition table; ready-to-ship report cannot populate; shipped-date search empty | SHP-002/007/012/013 | High (Severity 1) | Blocks date-complete shipment tracking and two report clauses |
| DEF-10 | R-013 | ST-006, ST-012 | Flavour and container-size catalogues are read-only; no administrator maintenance | INV-001, ORD-004 | High | Blocks administrator maintenance of the order catalogue |
| DEF-11 | R-015 | ST-008 | Reshipment selector absent; shipping catalogue supports create and delete but not edit | SHP-004/005/006/010 | Medium | Conditional |
| DEF-12 | R-016 | ST-005, ST-013 | Orders entered in units rather than cases; form shows shipping as $0; printed order is not invoice-complete; client mock-up evaluation not recorded | ORD-003/005/006/007/013 | Medium | Conditional |
| DEF-13 | R-017 | ST-012, ST-013 | Print and help coverage is per-screen, not universal; no standardized system-message component | GEN-017, GEN-019–GEN-023 | Medium | Conditional |
| DEF-14 | R-018 | ST-002 | Idle interval is environment-controlled, not user-configurable; idle map is per-process; session token readable in localStorage | GEN-008 | Medium | Conditional; harden before LAN deployment |
| DEF-15 | R-019 | Not executable | No performance instrumentation or load test; commit target and multi-user LAN behavior unverified | GEN-002, GEN-003 | Medium | Conditional; evidence gap rather than a code defect |
| DEF-16 | R-020 | ST-010, ST-015 | Open-ticket report lacks date grouping; three transaction tables lack an actor; lost/damaged date range drops part of the final day | TKT-010, GEN-006 | Low | Does not block |
| DEF-17 | REQ-010 (no risk ID) | ST-011 | No account deactivation or role-change administration | REQ-010 | Medium | Conditional; record as R-022 |
| DEF-18 | R-021 | Deliverable review | No independent tester's report exists for the section the course template assigns to an independent team | Deliverable | High | Affects acceptance evidence, not software behavior |

### 6.4 Project defect profile

The project kept no separate defect tracker; defects and requirement gaps were recorded in the risk register and in the test results. The distribution below is from the working register and is reproduced from notebook §10.d.

| Period | New | Severity 1 | Severity 2 | Severity 3 | Severity 4 | Cumulative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 09/10–10/29 (initiation) | 3 | 0 | 1 | 1 | 1 | 3 |
| 10/30–11/21 (audit and decisions) | 5 | 1 | 1 | 3 | 0 | 8 |
| 11/22–11/30 (foundations) | 3 | 0 | 0 | 2 | 1 | 11 |
| 12/01–12/03 (modules and final) | 10 | 2 | 1 | 5 | 2 | 21 |

| Period | Opened | Closed | Remaining open | Reopened |
| --- | ---: | ---: | ---: | ---: |
| 09/10–10/29 | 3 | 0 | 3 | 0 |
| 10/30–11/21 | 5 | 0 | 8 | 0 |
| 11/22–11/30 | 3 | 0 | 11 | 0 |
| 12/01–12/03 | 10 | 10 | 11 | 0 |

Ten of 21 records are closed or resolved; 11 remain open (R-011 and R-012–R-021). No defect was reopened. Closure time is reported qualitatively because discovery timestamps for the earliest records were not instrumented; every closed record was resolved within one sprint of being entered.

### 6.5 Defect analysis

- **Defect removal was front-loaded into the final sprint.** 10 of 21 records were opened and closed between 12/01 and 12/03. That is a sign of deliberate final auditing, but it also means the module work was verified late. Earlier automated checks would have reduced the concentration.
- **The most valuable tests were structural, not end-to-end.** The schema harness caught two genuine defects that the API tests could not see, and the concurrency test proved a property no single-request test can. Both were cheap to run and should be extended.
- **Two defects existed because a second code path was added without the first path's rule.** The shipment event route bypasses the transition table (DEF-09), and the pre-C3 shipment path bypassed the reservation rule (DEF-05). Duplicated write paths are the recurring defect pattern in this codebase.
- **Test fixtures can hide defects.** Pre-populating lifecycle timestamps is the direct cause of DEF-09 surviving to final testing (F-05). Fixtures should build state through the same code the product uses or assert that the product produced it.
- **The open defects are concentrated, not scattered.** Eight of the ten software gaps fall into inventory maintenance, shipment lifecycle, and catalogue administration. There is no broad quality problem across the codebase; there are three unfinished areas.

---

## 7. Priority 1 Defects and the Release Decision

### 7.1 R-012 — Inventory has no write or maintenance surface

**Observed.** The inventory screen reads items with flavour, size and available stock; removals record a disposition and open a ticket for defects or spoilage; the disposition report works. There is no route for `POST`, `PATCH` or `DELETE` on inventory items, no planned-receipt list or conversion, no committed-stock display, and no movement-log view.

**Why it is Severity 1.** The seed populates inventory; after that, stock can only decrease. An administrator cannot add a new flavour item, restock after a delivery, or retire a discontinued product without direct SQL. The client asked for an inventory management subsystem, and the *management* half is not operable.

**What is not broken.** The schema, ledger functions, availability arithmetic, reservation integration and disposition reporting are correct and tested. This is missing application surface over a working model.

**Workaround.** Database seeding or direct SQL. Not acceptable for client operation.

**Acceptance test when fixed.** ST-006 must pass in full: create, retire, direct add, planned receipt to actual, committed-versus-available display, and a movement log showing actor, time, delta and disposition. Each new route needs unit tests in the same pull request.

### 7.2 R-014 — Shipment lifecycle dates and readiness

**Observed.** Shipments can be created with boxes, methods, vendors and rate-derived cost; status can be advanced; activity history is appended; loss and damage generate tickets; retention holds. But no route writes `shipped_at` or `delivered_at`. The shipped-date filter therefore matches nothing, the "Shipped" column on the shipped-not-delivered report is blank, and the ready-to-ship report filters an order status that no order in normal use reaches. Separately, the event endpoint writes shipment status directly and can skip the allowed-transition table.

**Why it is Severity 1.** "Shipment tracking" without dispatch and delivery dates is status tracking only. Two of the three required shipment reports cannot produce their stated content. The bypass is also a data-integrity risk: an administrator can move a shipment from packed to delivered without the rules that govern every other status change.

**What is not broken.** The status model, transition table, box model, cost derivation, loss/damage flow and retention are sound. Status changes are recorded in the append-only activity history, which is the only timestamp evidence available today.

**Workaround.** Read the activity history for the time a status changed. It is not what the reports or filters use, and it does not fix the report clauses.

**Acceptance test when fixed.** Stamp `shipped_at` on the transition to shipped and `delivered_at` on the transition to delivered; route the event endpoint through the transition table; derive ready-to-ship from actual order and shipment state. Tests must assert the timestamps after a real transition rather than pre-populating them.

### 7.3 Other factors affecting release

| Factor | Effect |
| --- | --- |
| No independent test report (R-021) | The section the template assigns to an independent team is filled by the team's own results. Acceptance evidence is weaker than intended. |
| Single tester, single machine, single browser family | No evidence for the "networked Windows environment" requirement (GEN-003) or for cross-browser behavior. |
| No performance measurement | GEN-002 cannot be confirmed; the five-second commitment is unverified either way. |
| Demo-scale data only | 32 customers, 230 orders, 218 shipments and 73 tickets prove wiring, not scale. No soak or volume test was run. |
| Two open business-policy questions | Whether a packed shipment counts as shipped for billing, and how a cancelled partially shipped order is billed. The code implements an interpretation; a client decision could change ORD-014 behavior after acceptance. |
| Local-only deployment by decision (DEC-005) | There is no hosted environment; LAN deployment has not been demonstrated. |
| Residual security exposure | Session token readable in localStorage; idle tracking held in one process. Both acceptable for local use, both must change before any shared deployment. |
| No CI | Suites are run manually. Nothing forces a test run on a pull request. |
| Test environment workaround | macOS AirPlay occupies port 5000; the API is reached at the LAN address. Documented, but a future tester can misdiagnose it. |

### 7.4 Release recommendation

**The test team recommends conditional release of build `03eb5ec` as the semester's initial tracking capability.**

Conditions of that recommendation:

1. **R-012 and R-014 are disclosed to the client as known limitations** in this report and in the notebook. No demonstration, documentation or acceptance conversation may describe Inventory Management as operable or shipment tracking as date-complete.
2. **R-012 and R-014 are the first work of the next increment**, with the acceptance tests in §7.1 and §7.2 and a regression run of the full suite.
3. **R-013 is scheduled with them**, because read-only catalogues block the same administrative workflow the client will try first.
4. **A client decision is obtained on the two billing-policy questions** before ORD-014 is represented as final.
5. **An independent test report is obtained or a documented waiver is agreed** for the section of the course template that requires one.

**If the acceptance standard requires all four functional areas to be operable without direct database access, the build should not be released as complete.** Under that standard, R-012 alone is a release blocker, and R-014 blocks the shipment-reporting requirements. Both are additive fixes to a sound schema, which is why the conditional recommendation is credible rather than optimistic.

---

## 8. Test Team Recommendations

### 8.1 Product and engineering actions

| ID | Recommendation | Priority | Suggested owner | Done when |
| --- | --- | --- | --- | --- |
| REC-01 | Build the inventory write surface: item create/retire, direct add, planned-receipt list and conversion, committed-stock display, movement log | P1 | Aaron | ST-006 passes in full with route tests in the same PR |
| REC-02 | Stamp `shipped_at` and `delivered_at` on transition; route the event endpoint through the transition table; derive ready-to-ship from real state | P1 | Aaron | ST-007 passes; tests assert timestamps after transitions |
| REC-03 | Add administrator CRUD for flavours and container sizes, reusing the shipping-catalogue admin pattern | P1 | Matthew | Admin can add, rename, reorder and retire values from the UI |
| REC-04 | Add the reshipment selector and wire catalogue editing into Shipping Settings | P2 | Alex | SHP-004/005/006/010 testable through the UI |
| REC-05 | Complete the invoice view: amount due, due date, invoice number; record the mock-up evaluation; represent shipping as incurred-at-shipment rather than a $0 placeholder | P2 | Matthew and Aaron | Printed order can be sent to a customer as an invoice |
| REC-06 | Extend print and screen help to every screen; add one shared system-message component; expand field help | P3 | Matthew | GEN-017 and GEN-019–GEN-022 met on every route |
| REC-07 | Make the idle interval an admin-editable validation setting read by the client; plan a shared idle store and httpOnly cookies before LAN deployment | P2 | Aaron | ST-002 passes; SEC review of the session storage decision |
| REC-08 | Add request-timing middleware and a small load test around order create and shipment create; document the LAN runbook | P2 | Patricia | GEN-002 measured with evidence; LAN path documented |
| REC-09 | Extend the open-ticket report with `group_by` for reported and closed dates; add actor columns where the class requires "all transactions"; fix the lost/damaged range end | P3 | Nicolaus and Aaron | TKT-010 and GEN-006 met |
| REC-10 | Add account deactivation and role change, and enter the gap in the risk register as R-022 | P2 | Unassigned | REQ-010 Partial becomes Implemented |
| REC-11 | Obtain the independent tester's report or agree a documented waiver | P1 (deliverable) | Patricia | Notebook §10.d carries an independent report or a signed waiver |
| REC-12 | Add CI that runs pytest, vitest, lint and build on every pull request, and keep the demo seed reproducible | P2 | Marco | A red build blocks merge |

### 8.2 Test-process actions

| ID | Recommendation | Rationale |
| --- | --- | --- |
| REC-13 | Stop pre-populating lifecycle timestamps in fixtures; assert that the product writes them | Direct cause of DEF-09 surviving to final testing (F-05) |
| REC-14 | Add automated assertions for every inventory route as it lands, in the same pull request | Prevent a second "schema works, app does not" gap |
| REC-15 | Add page-level frontend tests for the order, shipment and inventory screens, or a small Playwright suite for the three critical paths | The 39 frontend tests cover helpers only |
| REC-16 | Turn the system-test smoke (health, login, negative matrix, key reads) into a scripted, repeatable check | Manual execution is slow and easy to under-run |
| REC-17 | Send one code path per state change; delete or route duplicate write paths | Recurring defect pattern in §6.5 |
| REC-18 | Keep the partial results visible in the report rather than rounding them to pass | Nine ST cases are partial by design and must stay that way until fixed |
| REC-19 | Re-run the full regression, the schema harness and the concurrency test after R-012/R-014/R-013 land | The next increment touches the two most coupled modules |
| REC-20 | Capture test severities and discovery dates per defect at the time of discovery | The aggregate defect profile is accurate but cannot be reconstructed per record |

---

## 9. Residual Risk and Limitations

- **Evidence coverage.** Results are from one tester on one macOS machine with Chromium-based browsers. They are reproducible from the committed seed and harness, but not independently verified.
- **Data scale.** The demo dataset proves wiring, not capacity. No volume, soak or multi-user concurrency test was performed.
- **Time-sensitive data.** The demo seed spans a fixed six-month window; date-sensitive cases should be re-run within that window or the seed regenerated with `make demo`.
- **Skipped tests.** Seven real-Postgres tests are skipped in the default suite by design. They pass when run through the harness and the concurrency job; a future runner must remember to run them.
- **Accepted risks.** R-011 records that the shipment interpretations (DEC-021/022) may need revision if the client decides the open policy questions differently. This is an accepted risk, not a defect.
- **Traceability.** `docs/audit/requirements-traceability.csv` holds the 105-row requirement-to-evidence matrix behind the 44/41/0 count. It is a local working file excluded from version control by `docs/audit/*`; the summary in notebook §6 is self-contained.

---

## 10. Sign-off

| Role | Name | Statement | Signature | Date |
| --- | --- | --- | --- | --- |
| Test Manager | Patricia Alfonso | Test plan, coverage and this report reviewed | ☐ | |
| System test author and executor | Aaron Cayanan | Results recorded accurately, including partials and open defects | ☐ | |
| Software Manager | Nicolaus Reyasbautista | Build and environment described correctly | ☐ | |
| Configuration Manager | Marco Munoz | Build `03eb5ec` matches the repository state | ☐ | |
| Requirements Manager | Alex Ivaniuk | Requirement IDs and coverage counts agree with the traceability matrix | ☐ | |
| Design Manager | Matthew Guiao | Print, help and UI findings reviewed | ☐ | |

---

## Appendix A — Traceability to the Project Notebook

| This report | Notebook section |
| --- | --- |
| Test strategy and environment | §10.a |
| Test procedures | §10.b |
| Test tool design and qualification | §10.c |
| Execution summary and system-test results | §10.d |
| Unit test plan and results | §8.b, §8.d |
| Integration test plan and results | §8.e, §8.g |
| Requirements coverage and known gaps | §6.b |
| Risk register and open issues | §9 |
| Defect profile | §10.d |
| Build and architecture | §7.a, §7.b |

## Appendix B — Reproducing the Test Run

```bash
# Stack
docker compose up --build

# Seed the demo dataset
make demo

# Backend suite (offline)
cd backend && source env/bin/activate
python -m pytest tests/ -q            # expect 455 passed, 7 skipped

# Real-Postgres schema and concurrency checks
bash backend/db/verify/verify_c1_schema.sh
TEST_DATABASE_URL=... python -m pytest tests/test_c3_concurrency.py -v

# Frontend
cd frontend
npm test                              # expect 39 passed
npm run lint
npm run build

# Live smoke (macOS AirPlay owns 127.0.0.1:5000)
curl http://192.168.64.2:5000/api/health
```

Demo accounts: `admin@dev.local` / `dev-admin-123` and `member@dev.local` / `dev-member-123`. The dataset can be rebuilt at any time with `make demo`; the schema harness creates and drops its own scratch database and never touches the development data.
