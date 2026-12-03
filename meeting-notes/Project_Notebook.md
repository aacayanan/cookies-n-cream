
# Project Notebook

### GitHub Repository: https://github.com/aacayanan/cookies-n-cream
## Submission Checklist

- [x] Cover page completed (final milestone, 12/03/26)
- [x] Signature page completed
- [x] Project plan documented (final status in §4.b)
- [x] Development estimate updated (estimated vs. measured size, §4.a)
- [x] Labor-hour estimate updated (reconciled to 83 itemized hours, §5 and §11)
- [x] Requirements updated (final status, class-requirement coverage, §6)
- [x] Design artifacts included (UML component architecture, ERD, database dictionary, UI prototypes, `docs/design/`)
- [x] Code and test artifacts included (§8 unit/integration tests, §10 system test)
- [x] Risk status updated (all risks dispositioned; new final-phase risks R-012–R-020, §9)
- [x] Independent system test documented (§10.a–10.c complete; 10.d records the team's final system-test execution — see the provenance note in §10.d)
- [x] Team timesheets updated (final timecard, §11)
- [x] At least five optional review items included (eight completed — see the Optional-Item Tracker)

---

## 1. Cover Page

### Deliverable Milestone

**Milestone:**  Final Project Notebook (initial tracking capability delivered)

### Project

**Project name:** Ice Cream Tracker 
**Project description:**  ICE TRACK is a web based business management application for managing customers, orders, inventory, shipments, and trouble tickets. The system will provide secure, role based access for administrators and members along with a dashboard for viewing business information and tracking order and shipment progress.

### Team

**Team name/number:**  Cookies and Cream
**Team members:** 
* Aaron Justin Garcia Cayanan
* Alex Ivaniuk
* Nicolaus Reyasbautista
* Marco Munoz
* Patricia Alfonso
* Matthew Guiao

### Report Date

**Date:**  12/03/2026

---

## 2. Signature Page

> [!note] Contribution Confirmation
> Each team member who contributed to this project notebook must sign below.

| Team member           | Role     | Contribution confirmed | Signature     | Date    |
| --------------------- | -------- | :--------------------: | ------------- | ------- |
| Aaron Cayanan         | PM       |           ☐            | Aaron Cayanan | 9/24/26 |
| Nicolas Reyasbautista | S/W Mgr  |           ☐            | Nicolaus Reyas| 10/29/26|
| Marcos Munez          | CM Lead  |           ☐            | Marco Munoz   | 10/29/26 |
| Patricia Alfonso      | Test Mgr |           ☐            | Patricia Alfonso | 10/29/26 |
| Matthew Guiao         | Des Mgr  |           ☐            | Matthew Guiao | 10/29/26 |
| Alex Ivaniuk          | Req Mgr  |           ☐            | Alex Ivaniuk  | 10/29/26 |
|                       | S/W Eng  |           ☐            |               |         |

---

## 3. Project Plan

### 3.a. Project Team

> [!important] Required Roles
> The team assignments must include a **Project Manager (PM)** and a **Test Manager**.

| Team member           | Role                 | Responsibilities                                                                                                          | Deliverables owned                                                                                         |
| --------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Aaron Cayanan         | Project Manager      | Coordinate the team, track progress and blockers, organize meetings, manage project scope, and support sprint planning.   | Meeting notes, project scope, sprint plans, Docker/setup coordination, GitHub management and organization. |
| Marcos Munez          | CM Lead              | Manage configuration control, GitHub frontend/backend initialization, and release consistency.                            | Configuration management plan, repository structure.                                                       |
| Patricia Alfonso      | Test Manager         | Identify test areas, create test cases, align tests with requirements, and coordinate testing activities.                 | Initial test plan, requirements-based test cases, test implementation/results.                             |
| Matthew Guiao         | Design Manager       | Design the main user screens, navigation, dashboard layout, and overall user interface sketch.                            | Screen designs, dashboard mockup, navigation/user-flow design.                                             |
| Alex Ivaniuk          | Requirements Manager | Organize and prioritize requirements, distinguish must-have and optional features, and track requirement converage.       | Requirements list, prioritized feature list, requirements traceability information.                        |
| Nicolas Reyasbautista | Software Manager     | Research and help manage the software stack, database approach, dependencies, and development standards.                  | Supabase/database research, software management guidelines, dependency documentation.                      |
| All members           | Software Engineer    | Implement application functionality, connect frontend and backend components, and help develop the core ICE TRACK system. | React/Flask setup, reusable components, API integration, database-connected features.                      |

### 3.b. Development Environment

#### Platform / Operating System

- **Development platform:** Local computers using Conda environments, Docker environment is desired. GitHub, Vite, React and Flask.
- **Operating system:** macOS, Windows, or Linux, depending on the team member's computer.
- **Target environment, if different:** Web browsers that are Chromium based, i.e. Google Chrome, Brave. The application is intended to be web-based.

#### Implementation Languages

- **Primary language(s):** JavaScript and Python
- **Frameworks/libraries:** React with Vite for the frontend. Flask for the backend/API. PyTest for test cases. Additional libraries will be documented in the project repository.
- **Version(s):** Versions will be standardized and recorded in the project repository. The team will used a shared Node.js version for React/Vite and a shared Python version through Conda for Flask.

#### Database Application

- **Database:** PostgreSQL, locally hosted through Docker Compose (update 12/01/26 — migrated off Supabase; see DEC-005 in `meeting-notes/DECISIONS.md`)
- **Version:** PostgreSQL 17 (`postgres:17-alpine` image in `docker-compose.yml`)
- **Hosting/deployment model: ** Everything runs locally: the database is a Docker Compose `db` service (all ten migrations in `backend/db/init/` auto-apply in filename order on a fresh volume), and the frontend and Flask backend run as Compose services or locally. The class deliverable is local-only; no deployment is planned. **Final environment (12/03/26):** `docker compose up --build` brings up Postgres 17, Flask on port 5000 and Vite on 5173; `make demo` resets and seeds the six-month demo dataset. On the development host, macOS AirPlay owns `127.0.0.1:5000`, so the API is reached at `192.168.64.2:5000`.

#### Rationale for Selection

The team selected React with Vite because it supports efficient development of a responsive web interface and provides a component-based structure for reusable dashboard, navigation, account, order, inventory, and shipment tracking screens. JavaScript was selected because the team is more familiar with it than TypeScript.

Flask was selected for the backend because it is lightweight, Python-based, and suitable for building the API that connects the React frontend to the database. Python is also accessible to the team and supports rapid development.

PostgresSQL was selected because ICE TRACK requires a structured relational database for users, roles, customers, orders, inventory, shipments, and trouble tickets. Supabase initially provided managed hosting and authentication services; on 12/01/26 the team migrated to a **locally-hosted Postgres** (DEC-005) after the cloud project became inaccessible (paused, no account permissions). Authentication moved in-house: a `users` table with bcrypt password hashes and backend-issued opaque session tokens in a `sessions` table, verified locally by the backend. The REST API contract to the frontend was preserved, so no frontend changes were required. This stack also supports local development through Conda/venv and version control through GitHub.


### 3.c. ICSM Common Case

- **Selected ICSM common case:** Information System / Business Information System
- **Rationale:** ICE TRACK is a web based business information system designed to manage customers, orders, inventory, shipments, and trouble tickets. The system will store and retrieve structured business data, provide different access levels for administrators and regular members, and display information through dashboards and reports. Its primary purpose is to support business operations and workflow management rather than perform scientific calculations, control hardware, or operate under real-time constraints. Therefore, the Information System common case is the best fit for the project.

### 3.d. Development Methodologies and Techniques

| Methodology or technique             | How it will be used                                                                                                                                                                                                                                                                      | Rationale                                                                                                                                                                                                                     |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Agile and incremental development    | The team will divide development into short sprints. Each sprint will focus on a small set of features, such as navigation, login, dashboard functionality, customer management, inventory, or shipment tracking. The team will review progress and adjust priorities after each sprint. | This allows the team to develop and test the system gradually instead of attempting to build the entire application at once. It supports flexibility when requirements change and makes it easier to identify problems early. |
| Prototyping and user-centered design | The team will create rough screen designs for the dashboard, navigation bar, account pages, order entry, inventory, shipment tracking, and trouble tickets before fully implementing them. These designs will guide frontend development and be reviewed by the team.                    | Prototyping helps the team visualize the user flow, identify usability issues early, and ensure that the final interface supports the needs of administrators and regular members.                                            |

---

## 4. Project Development Estimate

> [!warning] Living Section
> Update this section in subsequent deliverables.

### 4.a. Software Size

#### Estimation Method

Select one method discussed in class:

- [x] Lines of code
- [ ] Function points
- [ ] Object points

**Selected method:**  Lines of code
**Estimation assumptions:**  Estimates are based on the initial ICE TRACK scope and may change a requirements are refined. The estimates include code written by the team and exclude third-party libraries, frameworks, generated files, and configuration files. The estimates cover the first working version of the system.

#### Component-Level Estimates

| Component                             | Description                                                                       | Complexity (Low/Medium/High) | Estimated size | Unit | Assumptions                                                                             |
| ------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------- | -------------: | ---- | --------------------------------------------------------------------------------------- |
| Frontend interface                    | React pages, dashboard, navigation bar, account pages, and reusable UI components | Medium                       |           1800 | LOC  | Includes the main screens and responsive navigation                                     |
| User authentication and roles         | Login, invited-account onboarding, user roles, and role based dashboard access    | Medium                       |            800 | LOC  | Assumes administrator created invitations                                               |
| Backend API                           | Flask routes and business logic connecting the frontend to the backend            | High                         |           1800 | LOC  | Includes API endpoints for users, customers, orders, inventory, shipments, and tickets  |
| Database integration                  | Supabase/PostgreSQL schema, queries, relationships, and connection logic          | Medium                       |            700 | LOC  | Includes tables for users, customers, orders, inventory, shipments, and trouble tickets |
| Order and inventory mangement         | Customer creation, order entry, inventory checking, and inventory updates         | High                         |           1600 | LOC  | Covers the core order and inventory workflow                                            |
| Shipment tracking and trouble tickets | Shipment activity logs, tracking status, ticket creation, and ticket viewing      | High                         |           1300 | LOC  | Includes basic shipment progress and support ticket funcitonality                       |
| Testing and utilities                 | Test cases, validation, error handling, and helper functions                      | Medium                       |            900 | LOC  | Includes initial functional and integration testing                                     |
| **Total**                             |                                                                                   |                              |       **8900** |      |                                                                                         |

#### Final Measured Size (12/03/26)

The estimate was measured against the delivered build (`main` at `03eb5ec`) with `wc -l`, excluding `node_modules`, the Python virtual environment, generated files, and third-party libraries. Production lines are hand-written source only; test lines are listed separately because the original estimate treated testing as one small component (900 LOC).

| Layer | Files / area | Measured LOC | Original estimate | Variance |
| --- | --- | ---: | ---: | ---: |
| Frontend (production) | `frontend/src/**/*.js(x)`, excluding `*.test.js` and `index.css` | 11,629 | 1,800 (interface) + 800 (auth/roles) = 2,600 | +9,029 |
| Backend (production) | `app.py`, `auth_store.py`, `ticket_routes.py`, `ticket_store.py`, `dashboard_logic.py`, `order_logic.py`, `shipment_logic.py`, `db/connection.py` | 6,885 | 1,800 (API) + 1,600 (orders/inventory) + 1,300 (shipments/tickets) = 4,700 | +2,185 |
| Database | `backend/db/init/*.sql` (10 migrations; 32 tables, 13 enums) plus 300 lines of rollback SQL | 1,695 | 700 | +995 |
| **Production total** | Frontend + backend + schema | **20,209** | **8,000** (2,600 + 4,700 + 700) | **+12,209 (+153%)** |
| Tests (production-supporting) | `backend/tests/*.py` + `conftest.py` (7,272); frontend `*.test.js` (335) | 7,607 | 900 | +6,707 |
| **All code** | Production + tests | **27,816** | **8,900** | **+18,916 (+212%)** |

**Result:** the delivered system is roughly **2.5× the estimated production size** (3.1× counting tests). The overrun is concentrated in the frontend (a 25-route, fully wired SPA rather than the estimated set of basic pages), the four later schema migrations (C1, C3, C4, C5), and the C6 print/help/report surface, none of which were fully scoped in the initial estimate. Test code grew 8.5× because the team added an offline 455-case pytest suite and a 39-case frontend suite instead of the estimated 900 lines. Section 12 analyzes the causes and the lessons.

### 4.b. Schedule

**Scheduling tool:**  GitHub Workspace


#### Third-Level Development Tasks

| WBS ID | Major activity     | Third-level task                                                           | Lead                | Planned start | Duration | Predecessor(s) | Successor(s) | Critical path? | Progress/status |
| ------ | ------------------ | -------------------------------------------------------------------------- | ------------------- | ------------- | -------- | -------------- | ------------ | :------------: | --------------- |
| 1.1    | Project planning   | Confirm scope, requirements, and user flow                                 | Alex / Alex         | Week 1        | 2 days   | None           | 1.2, 1.3     |       x        | Completed       |
| 1.2    | Design             | Create dashboard, navigation, and main screen designs                      | Matthew             | Week 1        | 5 days   | 1.1            | 1.4          |       x        | Completed       |
| 1.3    | Technical setup    | Configure React, Flask, Supabase, GitHub Workspace, and local envrionments | Tony / Nico         | Week 1        | 5 days   | 1.1            | 1.4          |       x        | Completed       |
| 1.4    | Core development   | Implement navigation, login, user roles, and dashboard                     | Aaron / Tony        | Week 2        | 5 days   | 1.2, 1.3       | 1.5          |                | Completed (12/03/26) |
| 1.5    | Core workflow      | Implement customer creation, order entry, and inventory checking           | Tony / Nico         | Week 3        | 7 days   | 1.4            | 1.6          |                | Completed (12/02/26) |
| 1.6    | Tracking ffeatures | Implement shipping tracking, activity logs, and trouble tickets            | Alex / Tony         | Week 4        | 7 days   | 1.5            | 1.7          |                | Completed (12/03/26) |
| 1.7    | Testing            | Create and execute test cases, fix defects, and verify requirements        | Patricia            | Week 5        | 5 days   | 1.6            | 1.8          |                | Completed (12/03/26) |
| 1.8    | Finalization       | Complete documentation, final corrections, and demonstration preparation   | Aaron / All members | Week 6        | 5 days   | 1.7            | None         |                | Completed (12/03/26) |

#### Critical Path

**Critical-path tasks:**  1.1 -> 1.3 -> 1.4 -> 1.5 -> 1.6 -> 1.7 -> 1.8
**Expected project duration:**  Approximately six weeks
**Actual project duration:**  Approximately twelve weeks (09/10/26 – 12/03/26)
**Schedule constraints:**  Team members class and work schedules, time required to learn the technology stack, dependency on database and backend setup, testing time, and possible changes to project requirements. The largest actual constraint was the mid-project Supabase-to-local-Postgres migration (DEC-005), which invalidated part of the authentication and data work and added roughly one week.

#### Progress Against Plan (Final — 12/03/26)

The table below is the required comparison of planned performance to actual performance. Section 12.a analyzes each variance and its cause.

| Measure | Planned | Actual | Variance | Explanation |
| --- | --- | --- | --- | --- |
| Software size | ~8,900 LOC | 20,209 production LOC + 7,607 test LOC | +12,209 production (+153%) over the 8,000 production estimate; +212% including tests | The estimate omitted the C1/C3/C4/C5 migrations, the full wired SPA, and the C6 print/help/report surface. Test code grew 8.5× over the 900-line allowance. |
| Labor hours | 280 estimated | 83 itemized | −197 (−70%) | Each activity finished in fewer logged hours than estimated, but the itemized log covers only the hours team members recorded; the size overrun and twelve-week duration show the estimate was low, not that the work was easy. The estimate assumed a smaller system. |
| Schedule | 6 weeks (Week 1–6 WBS) | ~12 weeks (09/10 – 12/03) | +6 weeks | Setup and planning ran 9/10–10/29; implementation concentrated 11/22–12/03. The mid-project database migration, the decision round (D1), and the security foundation (A1/A2/B1) consumed the slip. |
| Scope (class requirements) | 85 class requirements + 11 team REQs | 85 class requirements traced: 44 Met, 41 Partial, 0 Missing | 41 partial | The functional modules are complete end-to-end; the partials are concentrated in inventory write/maintenance surfaces, a few shipment lifecycle timestamps, and polish items (print/help coverage, invoice completeness). Details in §6.b and §9. |
| Quality | Defects resolved before delivery; automated regression coverage | 455 backend + 39 frontend tests passing; lint clean; production build clean; 10 risks closed/resolved, 11 open (none blocking delivery) | — | The automated suite is the strongest quality signal; the open risks are documented in §9 with dispositions. |
| Process | JAD/prototype-driven, six-week plan | Decision log (DEC-002–DEC-023), 50 merged PRs, feature branches, review gates | — | The team adopted an explicit decision-record practice and PR-per-ticket workflow instead of formal JAD sessions; prototypes exist as sketches and wired screens, but no JAD session minutes were recorded. |

---

## 5. Total Labor-Hour Estimate

> [!warning] Living Section
> Update this section in subsequent deliverables.

| WBS ID / Task                               | Team member or role      | Estimated hours | Actual hours | Remaining hours | Notes                                                                           |
| ------------------------------------------- | ------------------------ | --------------: | -----------: | --------------: | ------------------------------------------------------------------------------- |
| 1.1 Scope, requirements, and user flow      | Aaron / Alex             |              20 |            2 |              18 | Project scope and requirements organization; D1 decisions (11/28/26)   |
| 1.2 Screen and dashboard design             | Matthew / Nico            |              20 |            7 |              13 | Dashboard, navigation, and main-screen designs; customer-maintenance wireframes (5 h, 12/03/26) |
| 1.3 Technical and repository setup          | Tony / Nico / Marcos / Aaron |          40 |         11.5 |            28.5 | React, Flask, Supabase, Docker, GitHub; includes the local-Postgres migration (DEC-005) |
| 1.4 Login, roles, navigation, and dashboard | Aaron / Tony             |              45 |         17.5 |            27.5 | Initial frontend/backend integration; B1 RBAC + invitation flow (12/01/26); A1 endpoint auth (11/28/26); real-data dashboard and redesign (12/03/26) |
| 1.5 Customer, order, and inventory features | Tony / Nico / Aaron      |              50 |         17.5 |            32.5 | Customer records, order entry, inventory checking; C1 schema, C2 customers, C3 orders (~4 h), inventory flavor cards; includes 3 h of C6 invoice/help/report work apportioned here |
| 1.6 Shipment tracking and trouble tickets   | Alex / Tony              |              40 |         14.5 |            25.5 | C4 shipments (12/02/26); C5 tickets (Nico, 6 h); TKT-009 print (12/03/26); includes 4 h of C6 shipment/ticket reports apportioned here |
| 1.7 Test planning and execution             | Patricia / Aaron         |              35 |            9 |              26 | Test cases, requirements coverage, defect testing, integration results |
| 1.8 Documentation and final demonstration   | Aaron / All members      |              30 |            4 |              26 | Database documentation/ERD refresh, notebook updates, demonstration preparation |
| **Total**                                   |                          |         **280** |        **83** |         **197** | Reconciled from the itemized §11 activity log (76 h) plus Marco's 7 h C6 entry; the 7 h is apportioned 3 h/4 h across 1.5/1.6 in this table |

---

## 6. Requirements

> [!warning] Initial Delivery
> Include all of **6.a** and only a high-level version of **6.b** initially. Expand both in later deliverables.

### 6.a. Statement of Scope / Understanding of the Problem

#### Overall Functionality

ICE TRACK will be a web-based business management application for managing customers, orders, inventory, shipments, and trouble tickets. The system will allow authorized users to log in through administrator-issued invitations and access features based on their assigned role.

The initial delivery will focus on the basic user flow, dashboard, authentication, customer creation, order entry, and the connection between the React frontend, Flask backend, and Supabase database.

**Implementation status (10/29/26):** The first increment is running: public routes (`/` landing page, `/login`, `/signup`, `/onboarding`) plus a protected app shell (`/dashboard`, `/customers`, `/orders`, `/inventory`, `/shipments`, `/trouble-tickets`, `/account`). Account creation currently uses self-service signup at `/signup` — users are created pre-confirmed through the backend's admin API — while administrator-issued invitations (UC-01) remain planned. Shipment tracking has a first-draft page on branch `Alex---Shipment-Tracking-page` (commit `1744678`).

**Update (12/01/26):** The backend migrated off Supabase onto locally-hosted Postgres (DEC-005): self-managed auth (`users` table + bcrypt), opaque session tokens in a `sessions` table, and psycopg 3 data access. The session lifecycle (A2, GEN-007/008) is implemented: a 5-minute idle timeout (DEC-004, `SESSION_IDLE_TIMEOUT` env), expiry-aware client guard, server-side logout (`POST /api/logout`, durable revocation), cross-tab timer sync, and a top-right auto-sign-out countdown badge. Open signup remains temporarily; DEC-003 (invitation flow) retires it in a later ticket.

**Update (12/01/26, ticket B1 — RBAC):** Role-based access control is implemented against the org-based revision of DEC-002 (see `meeting-notes/DECISIONS.md`): a new `organizations` tenancy layer (`profiles.org_id`; `customers`/`orders`/`shipments`/`trouble_tickets` carry `org_id`; inventory stays global), `login_required` now loads the caller's profile on every protected request (deny-by-default 403 for missing profiles, deactivated accounts barred, role changes take effect immediately), and a `require_role` decorator gates admin-only endpoints. Open signup is retired (DEC-003 core): `/api/signup` returns 410, replaced by the invitation flow — org-admin-only `POST /api/invitations` (7-day single-use tokens stored as SHA-256 hashes) and public `POST /api/invitations/<token>/accept` creating the account with the invited role + organization — plus a dev seed script (`backend/db/seed_dev.py`) for the first admin. Frontend: the session carries `role`/`org`, `/accept-invite` replaces `/signup`, and an admin-only Invitations page manages links (hidden for members; the backend enforces regardless). 71 pytest cases pass offline; the full matrix was verified end-to-end in Docker (admin invite → member accept → member 403 on admin ops → deactivation bars the next request).

**Update (12/02/26, ticket C4 — Shipments):** The shipment module is live end-to-end against the local Postgres (REQ-008, UC-07, SHP-001–SHP-014, GEN-030, NB-004). A shipment carries its boxes, each with its own shipping method and vendor (SHP-003); the shipping cost is derived from the maintained rate, never from the client (DEC-021). The shipping catalogue — a global destination-region list and the organization's methods, vendors and rates — is admin-maintained, and a vendor is offered for an order only when the shipping types agree and a rate exists for the destination region (SHP-004/005/006). Shipments are queryable by customer, destination, status and dates (SHP-007); every status change appends to the append-only activity history (NB-004); a lost or damaged box stores the problem, vendor and cost and opens a linked trouble ticket (SHP-008/009); a reshipment points back at the original (SHP-010); and a `BEFORE DELETE` trigger retains shipment status until 30 days past the later of full delivery and payment (SHP-011). The three shipment-status reports land as JSON endpoints, with the print facility to follow in C6 (SHP-012/013/014). A customer shipping address can no longer change once the customer has a shipment (GEN-030). **Two C4 criteria were blocked on C3 at the time**: consuming order reservations when a partial shipment is created, and billing shipping charges already incurred when a shipped order is modified or cancelled (ORD-014) — the data both need (the shipped quantity per order line and the rate-derived shipping cost) shipped with C4. That follow-up work (issue #34, under #17) — consuming reservations on shipment, billing incurred shipping charges, populating `payment_received_at` with the order payment date (ORD-015), and widening `GET /api/orders` while keeping the shipment form's shape — is completed by C3 below.

**Update (12/02/26, ticket C3 — Order entry):** The Orders module is live end-to-end against the local Postgres (REQ-006, UC-05, ORD-001/003/005/006/008–012/015, GEN-028/031/032). An order carries multiple inventory lines (flavor + container size), server-computed line costs, the requested shipping type, the desired receipt date and expected ship date, and a total that includes the rate-derived shipping once a shipment exists; a client-supplied price, total or shipping cost is ignored. Entry checks stock and reserves the full requested quantity atomically — the conditional `quantity_committed` update is re-evaluated under the row lock, and an auditable `inventory_reservations` row records the claim. A shortage returns the available quantity and the next planned-receipt date, and the user can raise a trouble ticket (ORD-011). Order-size limits are enforced by customer status: preferred unlimited, OK $3,000, shaky $500 (ORD-012). Payment dates are recorded in `order_payments` and mirrored to `shipments.payment_received_at` so the C4 retention trigger has its milestone (ORD-015). Cancelling an unfinished order releases its reservations and restores `quantity_committed`; a partially shipped order keeps the unshipped balance reserved, and cancelling or modifying after shipment bills the shipping already incurred (ORD-014). The C4 handoff is complete: `POST /api/shipments` consumes reservations for exactly the shipped quantity, and `GET /api/orders` was widened while keeping the shipment form's `items[]` shape. DEC-023 records the interim order-lifecycle, reservation, limit and role rules (DEC-006/008/009/010 remain open); print/invoice (ORD-013/016) stays with C6 and the ticket lifecycle with C5. The new schema migration (`04_20261202_c3_orders.sql` + rollback) and its verification harness, 291 offline pytest cases (4 skipped real-Postgres checks), the concurrency test (two simultaneous 7-unit reservations against 10 available — exactly one succeeds), and a live create → partial-shipment → cancel → payment walkthrough all pass. Estimated 3–5 hours.

**Update (12/02/26, ticket C2 — Customers):** The Customers module is live end-to-end against the local Postgres (REQ-005, UC-04, ORD-002). Five org-scoped routes cover list/detail/create/update/delete: both roles read their own organization's customers, while create/update/delete are admin-only (DEC-002). Each customer stores a `preferred`/`ok`/`shaky` status plus separate shipping and billing address rows; names are free text stored verbatim, so hyphenated components survive (GEN-013, e.g. "Mary-Jane Smith-Lee"). Validation requires a name and shipping address line 1, restricts status to the enum values, and format-checks an optional email (GEN-010); billing defaults to shipping. Search uses the DEC-020 syntax — `*` any run and `?` one character, with literal `%`/`_` escaped — translated to a bound `ILIKE` across name, email, and phone (GEN-014, UT-028). Deletes are hard deletes and return 409 when an order references the customer. The previously mock-only `Customers`/`CustomerNew`/`CustomerDetail` pages now read and write the API through `frontend/src/lib/customers-api.js`; the placeholder data module was removed, and Add/Edit/Delete are hidden for members (the backend enforces regardless). 105 pytest cases pass offline (1 skipped: the real-Postgres schema check); the CRUD, validation, search, RBAC, 409, and 503 paths were also exercised against the live database.





**Update (11/22/26):** Data endpoints are now enforced server-side: a `login_required` decorator on the backend verifies the `Authorization: Bearer` token against Supabase Auth and rejects unauthenticated, invalid, or expired requests with 401 (`/api/health`, `/api/login`, and `/api/signup` remain public). The `/api/inventory` table-name mismatch was fixed (`inventory_items`), and CORS is restricted to a configurable origin allowlist (`CORS_ORIGINS`). This closes the API-side halves of risks R-002 and R-005.

**Final update (12/03/26, tickets C5 and C6 — Trouble tickets, reports, print and help):** The last two increments are live end-to-end. **C5** completes the trouble-ticket subsystem (REQ-009, UC-08, TKT-001–TKT-009): manual internal and customer-facing tickets with distinct reporters, the reported/detected/resolved dates and free-text resolution, the open → being worked → closed lifecycle, the admin-maintained typical-problem and recommended-action lists, query filters for customer, problem type, status, reported date and resolved date, and automatic ticket creation from inventory defects/spoilage and shipment loss/damage (order shortages raise a user-requested ticket per ORD-011). **C6** adds the cross-cutting delivery surface: print/preview with report headers (GEN-017/018), server-stored context-sensitive help that admins can edit (GEN-019–022), user-maintained field value lists on F4/Alt+↓ (GEN-012), admin-maintained validation parameters (GEN-011), and the outstanding-invoices, inventory-disposition, shipment-status and ticket reports with an Excel-importable CSV export (ORD-016, INV-010, SHP-012–014, TKT-009–013). The demo seed was rebuilt as a one-command, six-month presentation dataset (`make demo`, PR #50), the dashboard was redesigned with real KPIs and a trend chart, and the landing/login pages received final artwork.

**Final system-test status (12/03/26):** 455 backend pytest cases and 39 frontend vitest cases pass, `npm run lint` is clean, and `npm run build` succeeds. Live execution against the Docker stack (Postgres 17 + Flask + Vite with the demo dataset) returned 200 for every implemented read/report endpoint in 11–54 ms, 401 for tokenless and bad-credential requests, 403 for a member's admin-only request, and 401 after logout. The audit also established the remaining requirement gaps recorded in §6.b and §9: **inventory has no write/maintenance surface** (no item create/retire, no planned-receipt create/receive, committed stock not shown, flavor/container-size lists not admin-editable), **shipment `shipped_at`/`delivered_at` are never written by the API** (so shipment-date search and the "shipped" column of the report are blank, and the ready-to-ship report cannot populate from real orders because no order reaches `ready_to_ship`), and several polish items remain (order-form shipping is a $0 placeholder, the printed order is not invoice-complete, reshipment and catalogue-edit UI controls are missing, and print/help coverage is not yet every screen).


#### Performance-Related Requirements

The following performance requirements are preliminary and may be refined during later deliverables:
* The login page should respond within approximately three seconds under normal usage.
* Dashboard pages should load within approximately three seconds after successful authenticaiton.
* Common API requests should return a response within two seconds under normal usage.
* The system should support multiple authorized users accessing the application at the same time.
* Inventory and shipment updates should be saved accurately and reflected when the user refreshes the page.
* The system should display a clear error message when a request fail or required information is missing.
* The application should remain usable on current web browsers.


#### Use Cases

**UML use-case diagram:**

* Administrator: invites users, manages accounts and roles, views administrative metrics, and manages system information.
* Member: logs in, views the dashboard, creates customers, enters orders, checks inventory, tracks shipments, and creates trouble tickets.

| Use case ID | Use case name                        | Primary actor          | Goal                                                       | Preconditions                              | Outcome                                               |
| ----------- | ------------------------------------ | ---------------------- | ---------------------------------------------------------- | ------------------------------------------ | ----------------------------------------------------- |
| UC-01       | Accept invitation and create account | Member                 | Create an account using an administrator issued invittion  | The member has received a valid invitation | A member account is created and can be used to log in |
| UC-02       | Log in                               | Administrator / member | Access the ICE TRACK applicaiton securely                  | The user has a valid account               | The user is directed to the dashbaord                 |
| UC-03       | View dashboard                       | Administrator / member | View navigation options and relevant account information   | The user is logged in                      | The dashboard and metrics are displayed               |
| UC-04       | Manage customers                     | Administrator / member | Create and view customer records                           | The user is logged in and has permission   | Customer information is stored and displayed          |
| UC-05       | Enter and track order                | Member                 | Create an order and view its status                        | A customer record exists                   | The order is stored and its status can be tracked     |
| UC-06       | Manage inventory                     | Administrator / member | Check available inventory and update inventory information | The user is logged in and has permission   | Inventory quantities are updated                      |
| UC-07       | Track shipment                       | Administrator / member | Record and view shipment progress                          | An order exists and is ready for shipment  | Shipment status and activity history are displayed    |
| UC-08       | Create trouble ticket                | Administrator / member | Report and track an order or shipment issue                | The user is logged in                      | A trouble ticket is created and assigned a status     |

### 6.b. Requirements Analysis

#### Requirements Summary and Allocation

| Requirement ID | Functional area / feature / use case | Requirement | Allocation (Hardware/System Software/Application Software/User Process) | Increment/evolution | Priority | Final status (12/03/26) |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-001 | User account invitation and onboarding | Member accepts a 7-day single-use invitation; admin creates/inspects them | Application Software / User Process | Sprint 1 (B1) | High | **Implemented** — `POST /api/invitations`, accept endpoint, `/accept-invite`, admin Invitations page |
| REQ-002 | Secure login and logout | Password sign-on validated server-side; explicit logout revokes the session; idle timeout | Application Software | Sprint 1 (A1/A2/B1) | Critical | **Implemented** — bcrypt, opaque session tokens, durable revocation, DEC-004 timeout |
| REQ-003 | Role-based access for administrators and members | Stored role + org determines visible records and allowed actions | Application Software | Sprint 1 (B1) | Critical | **Implemented** — per-request profile load, `require_role`, org scoping |
| REQ-004 | Dashboard and navigation | One landing view with business counts, recent activity and alerts; one-click navigation | Application Software | Sprint 1; reworked 12/03 | Critical | **Implemented** — `GET /api/dashboard`, KPI cards, trend chart, recent orders |
| REQ-005 | Customer creation and customer viewing | Admin-maintained customer master with status and separate addresses | Application Software / User Process | Sprint 1 (C1/C2) | High | **Implemented** — org-scoped CRUD, wildcard search, address freeze |
| REQ-006 | Order entry and order status management | Multi-line orders, server totals, stock checks/reservations, limits, payments, cancel | Application Software / User Process | Sprint 2 (C3) | Critical | **Implemented** — with the ORD-006 invoice-completeness caveat noted below |
| REQ-007 | Inventory checking and updating | Track available vs. committed stock, planned receipts, dispositions, and maintain the item catalogue | Application Software / User Process | Sprint 2 (C1 + C6) | Critical | **Partial** — tracking, reservations, removals/dispositions, reports and defect/spoilage tickets are live; item create/retire, planned-receipt management, committed-stock display and movement-log UI are not |
| REQ-008 | Shipment tracking and activity logs | Boxes, methods/vendors/rates, loss/damage, reshipment, retention, status reports | Application Software / User Process | Sprint 2 (C4 + C3) | High | **Partial** — all structures and flows are live; the API does not stamp `shipped_at`/`delivered_at`, the ready-to-ship report cannot populate from real orders, and reshipment/catalogue edits lack UI controls |
| REQ-009 | Trouble-ticket creation and tracking | Internal and customer-facing tickets, lifecycle, query, reports, export, cross-module creation | Application Software / User Process | Sprint 3 (C5/C6) | High | **Implemented** — TKT-001–TKT-013, except the open-ticket report lacks date-reported/date-closed grouping |
| REQ-010 | Administrative metrics and account management | Dashboard metrics and account administration | Application Software | Later increment | Medium | **Partial** — dashboard metrics and invitations are live; deactivate/role-change account administration is not |
| REQ-011 | Data validation, error handling, and basic security | Validate on entry, honest errors, maintained parameters, basic security | Application Software | Sprint 1 and later increments | Critical | **Implemented** — server/client validation, maintainable limits and invoice terms, value lists, help, 401/403/409/503 mapping |

#### Class Requirement Coverage (Final Audit)

The class document was transcribed into 85 auditable requirement IDs in `meeting-notes/ICE_TRACK_AGENT_AUDIT_BRIEF.md` and traced against the delivered build on 12/03/26. The full evidence matrix is `docs/audit/requirements-traceability.csv` (105 rows, rebuilt during the 12/03 final audit; it is a local working file, excluded from version control by `docs/audit/*`). The summary below is self-contained. "Met" means the requirement is implemented end-to-end and verified; "Partial" means the core capability exists but a named clause is missing; "Missing" means no implementation.

| Source area | IDs | Met | Partial | Missing | Principal partials |
| --- | --- | ---: | ---: | ---: | --- |
| General (GUI, security, timeout, names, printing, help, navigation, cancellation) | GEN-001–GEN-032 | 15 | 17 | 0 | GUI is a SPA rather than movable windows; 5-second commit target unmeasured; idle interval not user-configurable; print/help not on every screen; entry-sequence control is per-form only; form cancellation restores no draft |
| Order entry and customers | ORD-001–ORD-016 | 10 | 6 | 0 | "Number of cases" not a field; flavor/size lists not admin-maintainable; mock-up evaluation not formally recorded; order-form shipping shows $0; printed order is not invoice-complete |
| Inventory management | INV-001–INV-010 | 2 | 8 | 0 | No inventory write surface (item create/retire, direct add, planned→actual conversion); committed stock not displayed; movement log not inspectable; disposition history not listed with order numbers |
| Shipment tracking | SHP-001–SHP-014 | 5 | 9 | 0 | Ship/delivery timestamps not written by the API; ready-to-ship report cannot populate; reshipment/catalogue-edit UI gaps; search UI narrower than the API; date-range boundary |
| Trouble ticket management | TKT-001–TKT-013 | 12 | 1 | 0 | Open-ticket summary lacks grouping by date reported / date closed |
| **Total** | **85** | **44** | **41** | **0** | See §9 risks R-012–R-020 for dispositions |

**Interpretation.** Every functional area has a working end-to-end implementation and no class requirement is wholly absent. The 41 partials cluster in three places: (1) **inventory maintenance** — the data model is complete but the write screens were not built; (2) **two shipment lifecycle timestamps** — `shipped_at`/`delivered_at` are displayed but never set by the API, which also weakens three shipment queries/reports; (3) **presentation polish** — print and help coverage, invoice completeness, and standardized messages. The first two are correctness gaps and are the highest-priority follow-up work; the third is completeness.

#### Known Requirement Gaps at Delivery

| # | Requirement | Gap | Disposition |
| --- | --- | --- | --- |
| 1 | INV-004/005/006/007/008 | No API/UI to create or retire inventory items, add stock directly, convert a planned receipt, or view the movement log; committed stock is not shown | Open — R-012 |
| 2 | INV-001/002, ORD-004 | `container_sizes` and `product_flavors` are read-only; no admin maintenance | Open — R-013 |
| 3 | SHP-002/007/012/013 | `shipped_at`/`delivered_at` never written; shipment-date search and the "shipped" column are blank; the event endpoint bypasses the transition table | Open — R-014 |
| 4 | SHP-012 | Ready-to-ship report filters `orders.status = 'ready_to_ship'`, which no real order reaches | Open — R-014 |
| 5 | SHP-010 | Reshipment link exists in the schema/API but has no UI control or report | Open — R-015 |
| 6 | SHP-004/005/006 | Shipping catalogue supports create/delete but not edit; an in-use vendor's rating/rate cannot be corrected | Open — R-015 |
| 7 | ORD-003/007 | Orders are entered in inventory units, not cases; the client mock-up has no recorded evaluation/revised design | Open — R-016 |
| 8 | ORD-005/006/013 | Order form shows shipping as $0 and total = subtotal; the printed order is not invoice-complete (no amount due/due date) | Open — R-016 |
| 9 | GEN-017/019–022 | Print/help coverage is not every screen; field help exists for customer/order fields only | Open — R-017 |
| 10 | GEN-023 | No standardized system-message component; messages are per-page | Open — R-017 |
| 11 | GEN-008 | Idle interval is env-controlled (5-minute default) but not user-configurable in the UI | Open — R-018 |
| 12 | GEN-002/GEN-003 | No performance/load measurement of the 5-second commit target or multi-user LAN path | Open — R-019 |
| 13 | TKT-010 | Open-ticket summary groups by priority/type but not by date reported or date closed | Open — R-020 |
#### Requirements Quality Discussion

Discuss the following:

- Completeness
	- Identify the major functions: authentication, dashboard access, customers, orders, inventory, shipments, and trouble tickets.
- Consistency
	- Requirements are consistent with the project scope and the user flow.
- Correctness
	- The requirements represent the team's understanding of the business problem.
- Clarity and lack of ambiguity
	- The team must define the exact permissions for administrators and members.
- Feasibility
	- The requirements are feasible using the current tech stack.
- Traceability
	- Each requirement will be connected to one or more use cases, design screens, implementation tasks, and test cases. GitHub will be used to track.
- Testability
	- The requirements can be tested through functional and integration tests.
- Changes required to resolve identified issues
	- The team needs to define detailed role permissions, exact dashboard metrics, required data fields, shipment status values, etc.

**Analysis (final):** The requirements are organized around the main ICE TRACK workflow and are allocated to React pages/components, Flask routes and the pure logic modules, PostgreSQL structures (locally hosted since 12/01/26 — DEC-005), and user processes. Each of the 85 class requirement IDs now has a traced implementation location and a verification status in `docs/audit/requirements-traceability.csv`; the summary above and the gap table record the 41 that are not fully met.

- **Completeness:** all four client functional areas plus the general requirements are represented. No requirement is wholly unimplemented; the incomplete clauses are named in the gap table.
- **Consistency:** the requirements are consistent with the delivered scope and user flow. The recorded changes of interpretation (DEC-002/003/004/005/020/021/022/023) are the only deliberate divergences, and each is dated and traceable.
- **Correctness:** the requirements reflect the client's business rules — three customer statuses with the $3,000/$500 limits, reservation-before-sale, rate-derived shipping, retention, cross-module tickets. Two policy questions remain open for the client (packed-vs-shipped billing; open-ticket report grouping).
- **Clarity:** the admin/member permission matrix was ambiguous initially and is now explicit in DEC-002 (revision B1): both roles read their own organization's records; writes are admin-only except order creation and shipment acknowledgement.
- **Feasibility:** every requirement is feasible with the delivered React/Flask/Postgres stack; no requirement depends on an unavailable service.
- **Traceability:** requirement → use case → design → ticket → test links are recorded in §6, §7, §8, §10 and the CSV.
- **Testability:** every requirement is testable at the API, schema or UI level; the system test in §10 maps each functional area to at least one ST case.
- **Changes required:** complete the inventory write/maintenance surface, stamp the shipment lifecycle timestamps, and finish the print/help/invoice polish (§9, R-012–R-020).

#### Quantitative Requirements Summary

The final count is the 85 class requirement IDs transcribed in the 11/21 audit brief. The first draft tracked 11 team REQs; those were re-expressed as class IDs, so **Initial + Added − Deleted = Final** for every row. "Changed" counts requirements whose interpretation was revised by a recorded decision.

| Functional area | Initial count | Added | Deleted | Changed | Final count entering top-level design |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dashboard and navigation (GEN-023–GEN-026) | 1 | 3 | 0 | 1 | 4 |
| Customer and order management (ORD-001–016, GEN-009/013/014/028/030) | 2 | 19 | 0 | 3 | 21 |
| Inventory management (INV-001–010, GEN-006) | 1 | 10 | 0 | 2 | 11 |
| Shipment tracking and activity logs (SHP-001–014) | 1 | 13 | 0 | 2 | 14 |
| Trouble-ticket management (TKT-001–013) | 1 | 12 | 0 | 1 | 13 |
| Validation, security, and error handling (remaining GEN IDs) | 5 | 17 | 0 | 4 | 22 |
| **Total** | **11** | **74** | **0** | **13** | **85** |

**Changes of interpretation (decisions):** DEC-002 (org-tenancy instead of per-object ACLs), DEC-003 (invitations replace open signup), DEC-004 (5-minute idle timeout), DEC-005 (local Postgres instead of Supabase), DEC-020 (wildcard `*`/`?`), DEC-021/DEC-022 (shipment model, address freeze), DEC-023 (order lifecycle/limits). The numeric totals above include the re-decomposed class IDs, so they do not double-count the original 11 team REQs.

---

## 7. Design

### 7.a. Top-Level Architecture

**Architecture diagram:**

[UML Component Architecture.pdf](https://github.com/user-attachments/files/34155055/UML.Component.Architecture.pdf)


**Selected architecture style:** Layered three-service architecture — React SPA (presentation) → Flask REST API (application) → local Postgres (data) with self-managed auth in the API layer. *(Updated 12/01/26 from "Supabase (data & authentication)" — see DEC-005.)*

**Rationale:** The team separates concerns cleanly: the browser never talks to the database directly, so all data access and business rules live in one Python codebase that can be validated and tested. Since 12/01/26 the database is a local Docker Compose service and authentication is implemented in the backend itself (bcrypt + opaque session tokens), removing the external Supabase dependency entirely. Each layer can be developed and swapped independently (the frontend is mocked against the API in tests; the DB seam `backend/db/connection.py` is monkeypatched in pytest), which suits a team distributing work across members.

| Project-specific component | Purpose and scope | Responsibilities | Connected components | Connector/interface |
|---|---|---|---|---|
| React SPA (`frontend/`) | All user-facing pages: landing, login, accept-invite, dashboard, customers, orders, inventory, shipments, trouble tickets, invitations (admin), account | Routing (react-router), form input and validation, session storage in localStorage (role/org aware), rendering | Flask REST API | JSON over HTTP (`fetch`, CORS; `VITE_API_URL`, default `http://127.0.0.1:5000`) |
| Flask REST API (`backend/app.py`, `ticket_routes.py`) | Backend service owning auth, roles, business rules and data access | Auth/roles: `/api/login`, `/api/logout`, `/api/invitations` (+ public accept); `/api/signup` retired (410). Data: `/api/dashboard`, `/api/customers`, `/api/orders` (create/list/detail/modify/cancel/payments/availability/shortage-ticket), `/api/inventory` (+ removals), `/api/flavors`, `/api/shipments` (boxes/events/loss-damage), `/api/shipping/{collection,options}`, `/api/trouble-tickets` (+ problem guide), `/api/help`, `/api/value-lists`, `/api/settings/validation`. Reports: shipment ready-to-ship/shipped-not-delivered/lost-damaged, outstanding invoices, inventory disposition, ticket open/problems/daily-status/CSV. Request validation, honest error mapping, bcrypt (`auth_store.py`), session issuance/revocation, DEC-004 idle timeout, per-request profile checks + `require_role` | React SPA (client), local Postgres (server) | JSON over HTTP from the frontend; psycopg 3 via the `backend/db/connection.py` seam |
| Local Postgres (`db` Docker service) | Relational database, Postgres 17 | **32 tables** (12 baseline + 20 added by C1/C4/C3/C5/C6), **13 enums**, 81 foreign keys, 134 indexes, `set_updated_at` triggers | Flask REST API | `DATABASE_URL` (localhost:5432 host-side, `db:5432` inside Compose) |
| Schema-as-code (`backend/db/init/*.sql`) | Versioned schema, ten forward migrations auto-applied in filename order on first container start, each with a paired rollback | Tables, enums, indexes, triggers, functions; manual fallback `psql "$DATABASE_URL" -f ...` | Local Postgres | `docker-entrypoint-initdb.d` mount |

### 7.b. Database Design

**Entity-relationship diagram:**

[database-erd.pdf](https://github.com/user-attachments/files/34155091/database-erd.pdf)

**Source:** `backend/db/init/` — `01_schema.sql` (ported 12/01/26 from `supabase/migrations/20261024000000_initial_schema.sql`, original authored by Marcos Munez, commit `491aada`, 10/25/26) plus nine forward migrations: `02_20261202_c1_schema_expansion.sql` (C1), `03_20261202_c4_shipments.sql` (C4), `04_20261202_c3_orders.sql` (C3), `05_20261202_c5_trouble_tickets.sql` (C5), `06_20261202_c6_help_content.sql`, `07_20261202_c6_value_lists.sql`, `08_20261202_c6_validation_settings.sql`, `09_20261202_c6_ticket_status_history.sql` (C6) and `10_20261203_inventory_flavor_images.sql` (inventory cards). Verified against the running database on 12/03/26: the schema defines **32 tables** — the 12 baseline tables plus `customer_addresses`, `product_flavors`, `container_sizes`, `planned_receipts`, `inventory_movements`, `regions`, `shipping_methods`, `shipping_vendors`, `shipping_rates`, `shipment_boxes`, `shipment_box_items`, `shipment_loss_damage`, `inventory_reservations`, `order_payments`, `ticket_typical_problems`, `ticket_recommended_actions`, `ticket_status_history`, `help_content`, `value_list_items` and `validation_settings` — and **13 enums** (`user_role`, `order_status`, `shipment_status`, `ticket_priority`, `ticket_status`, `customer_status`, `customer_address_kind`, `inventory_movement_type`, `inventory_disposition`, `planned_receipt_status`, `vendor_rating`, `shipment_loss_damage_type`, `reservation_status`), with 81 foreign keys and 134 indexes, auto-applied by the Compose `db` service on first start in filename order.

> [!note]
> **Migration convention (DEC-019, 12/02/26).** `01_schema.sql` is the baseline and is not edited by later tickets. Each schema change is a forward migration `backend/db/init/<NN>_<YYYYMMDD>_<slug>.sql` with a paired rollback in `backend/db/down/` — rollbacks live outside `backend/db/init/` because the Postgres image runs every top-level `*.sql` there on a fresh volume. There is no migration runner and no version table; applying to an existing volume is a documented manual step, and `backend/db/verify/verify_c1_schema.sh` verifies the chain against a scratch database.

**Design notes:**

- **(New 12/01/26, B1 — tenancy)** `organizations` is the customer-organization layer: `profiles.org_id` places every account in one org, and `customers`, `orders`, `shipments`, and `trouble_tickets` each carry `org_id` (own-org visibility is enforced by API-layer query scoping — both roles see only their own org's rows; the org admin is *not* a super admin). `inventory_items` stays global (supplier data; any org admin may write it). Child tables (`order_items`, `shipment_events`) scope via their parent FK.
- **(New 12/01/26, B1 — invitations)** `invitations` stores single-use links: the token is stored as a SHA-256 hash (`token_hash` unique), `expires_at` is 7 days out (DEC-003), and `accepted_at is null` means pending. Acceptance runs in one transaction (user + profile with the invited role/org + `accepted_at` update guarded by `accepted_at is null`, making concurrent double-accept fail cleanly).
- **(Updated 12/01/26)** Credentials live in the team-owned `users` table (bcrypt password hashes, unique email); the application-facing `profiles` table extends it 1:1 and holds the app role (`admin`/`member`), `org_id`, and `is_active`. Account creation happens only via invitation acceptance or the dev seed — both insert the user and profile rows in one transaction.
- **(New 12/01/26)** `sessions` stores one row per backend-issued opaque token (`token` text PK, `user_id` FK cascade, `expires_at`, `revoked_at`, `last_seen_at`). Logout marks the row revoked — revocation is durable across backend restarts; `login_required` resolves a Bearer token with one local join (no external auth service).
- A `set_updated_at` trigger maintains `updated_at` on the twelve mutable tables; `shipment_events` and `inventory_movements` are append-only and have no `updated_at`.
- `order_items.line_total` is a generated column (`quantity * unit_price`); unique constraints enforce one line per item per order and unique SKUs/tracking numbers.
- Referential rules: deleting an order cascades to its items and shipments; items referenced by orders and inventory referenced by order lines are `restrict`; `created_by`/`assigned_to` are `set null` so history survives user deletion.
- 38 indexes cover foreign keys and workflow columns (`status`, `category`, `assigned_to`), plus `shipment_events(shipment_id, occurred_at desc)` for shipment timelines and `inventory_movements(inventory_item_id, occurred_at desc)` for stock timelines.
- Row-level security was **dropped in the migration (12/01/26)**: with Supabase/PostgREST gone, the Flask backend is the only database client and connects as the table owner, so RLS would be inert. Access control is enforced in the API layer — `login_required` loads the profile per request and `require_role` gates admin-only endpoints (implemented in B1, 12/01/26, per the DEC-002 revision). The old "RLS enabled, no policies" posture applied only to the Supabase-hosted deployment.
- **(New 12/02/26, C1 — customers)** `customers.status` is a `customer_status` enum (`preferred`/`ok`/`shaky`, default `ok` — ORD-002, ORD-012). Shipping and billing addresses moved into a new `customer_addresses` child table with a `kind` discriminator and `unique (customer_id, kind)`; the old single address block was backfilled as the shipping address and dropped. `customers.name` stays free text so hyphenated names are stored verbatim (GEN-013, UT-026).
- **(New 12/02/26, C1 — products)** `product_flavors` and `container_sizes` are global, administrator-maintained reference lists (`is_active` retires a value, `sort_order` orders the list); `inventory_items` gained `flavor_id` and `container_size_id`. No `cases`, unit-conversion or price-basis column was added — DEC-006 is still open.
- **(New 12/02/26, C1 — inventory availability)** `inventory_items` gained `quantity_committed` (counter) and `quantity_available` (generated as `quantity_on_hand - quantity_committed`, so it cannot drift). Committed stock may not exceed on-hand; relaxing that for backorders is DEC-008.
- **(New 12/02/26, C1 — inventory ledger)** `inventory_movements` is an append-only history of every stock change: `movement_type` (`receipt`/`shipment`/`adjustment`), a signed `quantity_delta`, a `disposition` (`shipped`/`defective`/`spoilage`), the `order_id` a shipped disposition belongs to, `occurred_at`, and `created_by` (INV-006/007/008, GEN-006). `quantity_on_hand` is only ever changed by `apply_inventory_movement()`, which moves the counter and appends the ledger row in one transaction; `receive_planned_receipt()` performs the planned-to-actual conversion (INV-005) and refuses to convert a receipt twice. Retiring a product from the catalogue is `is_active = false` plus `deactivated_at`/`deactivated_by`.
- **(New 12/02/26, C1 — planned receipts)** `planned_receipts` holds the receipt schedule (`expected_date`, `expected_quantity`, `status`), and flips to `received` with a recorded `received_quantity` and `received_at` when converted. The shortage ETA ORD-009 asks for is `min(expected_date)` over the planned receipts for an item.
- **(New 12/02/26, C1 — scoping)** The new inventory tables are global, like `inventory_items`: they describe the supplier's stock pool, not one organization's records. `inventory_movements.order_id` crosses that boundary deliberately, so the API layer scopes it — a member sees only movements with no order, or whose order belongs to the caller's org. `customer_addresses` scopes through its parent `customers` row.
- **(New 12/02/26, C4 — shipment model)** The shipment module adds the shipping catalogue and the shipment's own structure. `regions` is **global** reference data — geography, like `product_flavors` — while `shipping_methods`, `shipping_vendors` and `shipping_rates` are **org-scoped**: they are one organization's commercial arrangements, so each carries `org_id` and an admin only ever sees their own (DEC-021). A vendor is authorized for a method when their `shipping_type` agrees and a `shipping_rates` row names that vendor, method and region; the rate row is both the authorization record and the price.
- **(New 12/02/26, C4 — boxes and quantities)** `shipment_boxes` carries the shipping method per box (SHP-003), so one shipment may mix methods and carriers. `shipment_box_items` records the shipped quantity per order line — the data C3 consumes reservations from. Full-versus-partial fulfillment is **derived** from those quantities against `order_items.quantity` rather than stored, so no flag can go stale as more boxes are added (DEC-021).
- **(New 12/02/26, C4 — frozen destination)** The shipped address is copied onto the shipment, so a later edit to the customer master cannot rewrite where the goods went. GEN-030 goes further and refuses the edit outright once the customer has a shipment: a shipping-address change returns 409, while a billing-address change and every non-address edit stay allowed (DEC-022).
- **(New 12/02/26, C4 — cost)** A shipping cost is always derived from the maintained rate; a client-supplied cost is ignored, the same rule C3 applies to order totals. `shipment_boxes.shipping_cost` is the rate for that box and `shipments.shipping_cost` is their sum — the figure ORD-014 will bill when a shipped order is modified or cancelled (DEC-021).
- **(New 12/02/26, C4 — retention)** Shipment status information is retained until 30 days past the **later** of full delivery and receipt of payment (SHP-011). `public.guard_shipment_retention()` is a `BEFORE DELETE` trigger on `shipments`: it refuses the delete with the custom SQLSTATE `ICE01` while the window is open, and when either milestone is missing — the milestone has not occurred, so the row is held. The guard also covers the `orders → shipments` cascade, so tearing down an order cannot erase shipments that are still retained. `payment_received_at` is C4-owned for now; ORD-015 belongs to C3, which will populate it (DEC-021).

#### Database Dictionary

> [!note]
> Primary keys are implicitly indexed; the *Indexed?* column marks additional indexes and unique constraints.

| Table | Field / attribute | Data type | Constraints | Primary key? | Foreign key / reference | Indexed? | Definition |
|---|---|---|---|:---:|---|:---:|---|
| organizations | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Customer organization identifier |
| organizations | name | text | NOT NULL, unique, non-blank check | ☐ | | ☑ | Organization name |
| organizations | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| organizations | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| profiles | id | uuid | NOT NULL, cascade delete | ☑ | users(id) | ☐ | Profile for each locally-managed user |
| profiles | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Organization the account belongs to |
| profiles | full_name | text | NOT NULL | ☐ | | ☐ | Display name, set at invitation acceptance |
| profiles | role | user_role | NOT NULL, default `member` | ☐ | | ☐ | Application role: admin or member |
| profiles | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Inactive accounts are disabled |
| profiles | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| profiles | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| customers | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Customer record identifier |
| customers | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| customers | name | text | NOT NULL, non-blank check | ☐ | | ☐ | Customer/company name |
| customers | email | text | | ☐ | | ☐ | Contact email |
| customers | phone | text | | ☐ | | ☐ | Contact phone |
| customers | status | customer_status | NOT NULL, default `ok` | ☐ | | ☑ | Status: preferred / ok / shaky (ORD-002) |
| customers | notes | text | | ☐ | | ☐ | Free-form notes |
| customers | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that created the record |
| customers | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| customers | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| inventory_items | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Inventory item identifier |
| inventory_items | sku | text | NOT NULL, unique, non-blank check | ☐ | | ☑ | Stock-keeping unit code |
| inventory_items | name | text | NOT NULL, non-blank check | ☐ | | ☐ | Item name |
| inventory_items | description | text | | ☐ | | ☐ | Item description |
| inventory_items | category | text | | ☐ | | ☑ | Item category, used for filtering |
| inventory_items | quantity_on_hand | integer | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Units physically in stock; changed only via `apply_inventory_movement()` |
| inventory_items | quantity_committed | integer | NOT NULL, default 0, ≥ 0, ≤ on-hand | ☐ | | ☐ | Units present but committed to unfilled orders (INV-002) |
| inventory_items | quantity_available | integer | generated always as (`quantity_on_hand - quantity_committed`) stored | ☐ | | ☐ | Units free to sell; derived, so it cannot drift |
| inventory_items | reorder_level | integer | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Threshold for reorder alerts |
| inventory_items | unit_price | numeric(12,2) | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Price per unit |
| inventory_items | flavor_id | uuid | NOT NULL, on delete restrict | ☐ | product_flavors(id) | ☑ | Flavor this product is sold as (INV-001) |
| inventory_items | container_size_id | uuid | NOT NULL, on delete restrict | ☐ | container_sizes(id) | ☑ | Container/package size of this product (INV-001) |
| inventory_items | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Inactive items are hidden |
| inventory_items | deactivated_at | timestamptz | | ☐ | | ☐ | When the product was retired from the catalogue |
| inventory_items | deactivated_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Who retired the product |
| inventory_items | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that created the record |
| inventory_items | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| inventory_items | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| orders | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Order identifier |
| orders | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| orders | order_number | bigint | generated always as identity, unique | ☐ | | ☑ | Human-readable sequential order number |
| orders | customer_id | uuid | NOT NULL, on delete restrict | ☐ | customers(id) | ☑ | Customer who placed the order |
| orders | status | order_status | NOT NULL, default `pending` | ☐ | | ☑ | Workflow status of the order |
| orders | notes | text | | ☐ | | ☐ | Free-form order notes |
| orders | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that entered the order |
| orders | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| orders | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| orders | requested_shipping_type | text | | ☐ | | ☐ | Requested shipping type shown on the order (ORD-005) |
| orders | requested_receipt_date | date | | ☐ | | ☐ | Desired receipt date (ORD-005) |
| orders | expected_ship_date | date | | ☐ | | ☐ | Expected ship date (ORD-005) |
| orders | subtotal_amount | numeric(12,2) | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Server sum of line totals (ORD-006) |
| orders | shipping_cost | numeric(12,2) | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Incurred shipping, the sum of the shipments (ORD-006) |
| orders | billed_shipping_amount | numeric(12,2) | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Shipping already billed (ORD-014) |
| orders | shipping_adjustment_amount | numeric(12,2) | NOT NULL, default 0 | ☐ | | ☐ | Incurred minus billed; positive = charge due, negative = refund (ORD-014) |
| orders | total_amount | numeric(12,2) | NOT NULL, default 0, ≥ 0 | ☐ | | ☐ | Subtotal plus shipping (ORD-006) |
| orders | payment_received_at | timestamptz | | ☐ | | ☐ | Latest payment date, mirrored to the order's shipments (ORD-015) |
| order_items | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Line-item identifier |
| order_items | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order this line belongs to |
| order_items | inventory_item_id | uuid | NOT NULL, on delete restrict | ☐ | inventory_items(id) | ☑ | Item ordered |
| order_items | quantity | integer | NOT NULL, > 0 | ☐ | | ☐ | Units ordered |
| order_items | unit_price | numeric(12,2) | NOT NULL, ≥ 0 | ☐ | | ☐ | Price per unit at time of order |
| order_items | line_total | numeric(12,2) | generated always as `quantity * unit_price` stored | ☐ | | ☐ | Computed line total |
| order_items | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| order_items | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| inventory_reservations | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Reservation identifier (C3) |
| inventory_reservations | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order holding the reservation |
| inventory_reservations | order_item_id | uuid | NOT NULL, on delete cascade, unique | ☐ | order_items(id) | ☑ | One reservation per order line |
| inventory_reservations | inventory_item_id | uuid | NOT NULL, on delete restrict | ☐ | inventory_items(id) | ☑ | Item reserved |
| inventory_reservations | quantity | integer | NOT NULL, > 0 | ☐ | | ☐ | Quantity reserved at order entry |
| inventory_reservations | consumed_quantity | integer | NOT NULL, default 0, 0 ≤ consumed ≤ quantity | ☐ | | ☐ | Quantity a shipment has consumed |
| inventory_reservations | status | reservation_status | NOT NULL, default `active` | ☐ | | ☑ | active / released / consumed |
| inventory_reservations | released_at | timestamptz | | ☐ | | ☐ | When the reservation was released |
| inventory_reservations | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| inventory_reservations | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| order_payments | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Payment identifier (C3) |
| order_payments | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order the payment belongs to |
| order_payments | amount | numeric(12,2) | NOT NULL, ≥ 0 | ☐ | | ☐ | Amount received |
| order_payments | received_on | date | NOT NULL | ☐ | | ☑ | Date payment was received (ORD-015) |
| order_payments | notes | text | | ☐ | | ☐ | Payment notes |
| order_payments | recorded_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Who recorded it |
| order_payments | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipments | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Shipment identifier |
| shipments | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| shipments | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order being shipped |
| shipments | carrier | text | | ☐ | | ☐ | Shipping carrier name |
| shipments | tracking_number | text | unique (org_id, tracking_number) | ☐ | | ☑ | Carrier tracking number, unique per organization (C4) |
| shipments | status | shipment_status | NOT NULL, default `pending` | ☐ | | ☑ | Current shipment status |
| shipments | shipped_at | timestamptz | | ☐ | | ☑ | Time the shipment left |
| shipments | estimated_delivery_date | date | | ☐ | | ☑ | Estimated delivery date |
| shipments | delivered_at | timestamptz | check ≥ shipped_at | ☐ | | ☐ | Actual delivery time |
| shipments | destination_address_id | uuid | on delete set null | ☐ | customer_addresses(id) | ☑ | Address the shipment went to (C4) |
| shipments | destination_address_line_1 | text | | ☐ | | ☐ | Frozen destination line 1 (C4) |
| shipments | destination_address_line_2 | text | | ☐ | | ☐ | Frozen destination line 2 (C4) |
| shipments | destination_city | text | | ☐ | | ☑ | Frozen destination city (C4) |
| shipments | destination_state | text | | ☐ | | ☐ | Frozen destination state (C4) |
| shipments | destination_postal_code | text | | ☐ | | ☐ | Frozen destination postal code (C4) |
| shipments | destination_region_id | uuid | on delete set null | ☐ | regions(id) | ☑ | Frozen destination region (C4) |
| shipments | shipping_cost | numeric(12,2) | NOT NULL, default 0, check ≥ 0 | ☐ | | ☐ | Rate-derived shipping charge (C4) |
| shipments | payment_received_at | timestamptz | | ☐ | | ☐ | Payment milestone for retention (C4; C3 populates it) |
| shipments | reshipment_of_shipment_id | uuid | on delete set null | ☐ | shipments(id) | ☑ | The shipment this one reships (C4) |
| shipments | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipments | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipments | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| regions | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Region identifier (C4) |
| regions | name | text | NOT NULL, unique | ☐ | | ☑ | Destination region name |
| regions | description | text | | ☐ | | ☐ | Region description |
| regions | sort_order | integer | NOT NULL, default 0 | ☐ | | ☐ | Display order |
| regions | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Whether the region is offered |
| regions | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| regions | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| regions | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipping_methods | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Method identifier (C4) |
| shipping_methods | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| shipping_methods | region_id | uuid | NOT NULL, on delete restrict | ☐ | regions(id) | ☑ | Region the method is valid in |
| shipping_methods | name | text | NOT NULL | ☐ | | ☑ | Method name, unique per org |
| shipping_methods | shipping_type | text | NOT NULL | ☐ | | ☐ | Type a vendor must match to carry it |
| shipping_methods | description | text | | ☐ | | ☐ | Method description |
| shipping_methods | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Whether the method is offered |
| shipping_methods | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipping_methods | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipping_methods | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipping_vendors | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Vendor identifier (C4) |
| shipping_vendors | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| shipping_vendors | region_id | uuid | NOT NULL, on delete restrict | ☐ | regions(id) | ☑ | Region the vendor is authorized in |
| shipping_vendors | name | text | NOT NULL | ☐ | | ☑ | Vendor name, unique per org |
| shipping_vendors | shipping_type | text | NOT NULL | ☐ | | ☐ | Types the vendor is authorized to carry |
| shipping_vendors | rating | vendor_rating | NOT NULL, default `ok` | ☐ | | ☐ | Vendor rating: preferred / ok / poor (SHP-006) |
| shipping_vendors | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Whether the vendor is authorized |
| shipping_vendors | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipping_vendors | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipping_vendors | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipping_rates | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Rate identifier (C4) |
| shipping_rates | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| shipping_rates | shipping_vendor_id | uuid | NOT NULL, on delete restrict | ☐ | shipping_vendors(id) | ☑ | Vendor the rate prices |
| shipping_rates | shipping_method_id | uuid | NOT NULL, on delete restrict | ☐ | shipping_methods(id) | ☑ | Method the rate prices |
| shipping_rates | region_id | uuid | NOT NULL, on delete restrict | ☐ | regions(id) | ☑ | Region the rate applies to |
| shipping_rates | rate | numeric(12,2) | NOT NULL, check ≥ 0 | ☐ | | ☐ | The price charged |
| shipping_rates | effective_from | date | NOT NULL, default current_date | ☐ | | ☑ | When the rate starts to apply |
| shipping_rates | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Whether the rate is offered |
| shipping_rates | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipping_rates | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipping_rates | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipment_boxes | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Box identifier (C4) |
| shipment_boxes | shipment_id | uuid | NOT NULL, on delete cascade | ☐ | shipments(id) | ☑ | Shipment the box belongs to |
| shipment_boxes | box_number | integer | NOT NULL, check > 0 | ☐ | | ☑ | Box number within the shipment |
| shipment_boxes | shipping_method_id | uuid | NOT NULL, on delete restrict | ☐ | shipping_methods(id) | ☑ | Method this box travels by (SHP-003) |
| shipment_boxes | shipping_vendor_id | uuid | NOT NULL, on delete restrict | ☐ | shipping_vendors(id) | ☑ | Vendor carrying this box |
| shipment_boxes | shipping_cost | numeric(12,2) | NOT NULL, default 0, check ≥ 0 | ☐ | | ☐ | Rate-derived charge for this box |
| shipment_boxes | notes | text | | ☐ | | ☐ | Box notes |
| shipment_boxes | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipment_boxes | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipment_boxes | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipment_box_items | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Line identifier (C4) |
| shipment_box_items | shipment_box_id | uuid | NOT NULL, on delete cascade | ☐ | shipment_boxes(id) | ☑ | Box the line is in |
| shipment_box_items | order_item_id | uuid | NOT NULL, on delete cascade | ☐ | order_items(id) | ☑ | Order line shipped |
| shipment_box_items | quantity | integer | NOT NULL, check > 0 | ☐ | | ☐ | Shipped quantity (what C3 consumes reservations from) |
| shipment_box_items | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipment_box_items | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipment_loss_damage | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Record identifier (C4) |
| shipment_loss_damage | shipment_id | uuid | NOT NULL, on delete cascade | ☐ | shipments(id) | ☑ | Shipment the box belonged to |
| shipment_loss_damage | shipment_box_id | uuid | on delete set null | ☐ | shipment_boxes(id) | ☑ | The affected box |
| shipment_loss_damage | problem_type | shipment_loss_damage_type | NOT NULL | ☐ | | ☐ | Lost or damaged (SHP-008) |
| shipment_loss_damage | description | text | NOT NULL | ☐ | | ☐ | What happened |
| shipment_loss_damage | shipping_vendor_id | uuid | NOT NULL, on delete restrict | ☐ | shipping_vendors(id) | ☑ | Vendor responsible |
| shipment_loss_damage | cost | numeric(12,2) | NOT NULL, check ≥ 0 | ☐ | | ☐ | Associated cost |
| shipment_loss_damage | ticket_id | uuid | on delete set null | ☐ | trouble_tickets(id) | ☑ | The trouble ticket this raised (SHP-009) |
| shipment_loss_damage | reported_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Who reported it |
| shipment_loss_damage | reported_at | timestamptz | NOT NULL, default now() | ☐ | | ☑ | When it was reported |
| shipment_loss_damage | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipment_loss_damage | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipment_events | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Event identifier |
| shipment_events | shipment_id | uuid | NOT NULL, on delete cascade | ☐ | shipments(id) | ☑ | Shipment the event belongs to (with occurred_at desc) |
| shipment_events | status | shipment_status | NOT NULL | ☐ | | ☐ | Status recorded by this event |
| shipment_events | location | text | | ☐ | | ☐ | Where the event occurred |
| shipment_events | notes | text | | ☐ | | ☐ | Event details |
| shipment_events | occurred_at | timestamptz | NOT NULL, default now() | ☐ | | ☑ | When the event occurred (part of timeline index) |
| shipment_events | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that recorded the event |
| shipment_events | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| trouble_tickets | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Ticket identifier |
| trouble_tickets | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| trouble_tickets | ticket_number | bigint | generated always as identity, unique | ☐ | | ☑ | Human-readable sequential ticket number |
| trouble_tickets | order_id | uuid | on delete set null, nullable | ☐ | orders(id) | ☑ | Related order, if any |
| trouble_tickets | shipment_id | uuid | on delete set null, nullable | ☐ | shipments(id) | ☑ | Related shipment, if any |
| trouble_tickets | title | text | NOT NULL, non-blank check | ☐ | | ☐ | Ticket summary |
| trouble_tickets | description | text | NOT NULL, non-blank check | ☐ | | ☐ | Full issue description |
| trouble_tickets | priority | ticket_priority | NOT NULL, default `medium` | ☐ | | ☐ | Priority: low/medium/high/urgent |
| trouble_tickets | status | ticket_status | NOT NULL, default `open` | ☐ | | ☑ | Workflow status of the ticket |
| trouble_tickets | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that opened the ticket |
| trouble_tickets | assigned_to | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile assigned to resolve it |
| trouble_tickets | resolved_at | timestamptz | | ☐ | | ☐ | Time the ticket was resolved |
| trouble_tickets | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| trouble_tickets | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| invitations | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Invitation identifier |
| invitations | org_id | uuid | NOT NULL, on delete cascade | ☐ | organizations(id) | ☑ | Organization the invitee joins |
| invitations | email | text | NOT NULL, non-blank check | ☐ | | ☐ | Invitee's email address |
| invitations | role | user_role | NOT NULL, default `member` | ☐ | | ☐ | Role the new account will receive |
| invitations | token_hash | text | NOT NULL, unique | ☐ | | ☑ | SHA-256 hash of the single-use token (raw token never stored) |
| invitations | expires_at | timestamptz | NOT NULL | ☐ | | ☐ | Expiry (7 days after creation, DEC-003) |
| invitations | accepted_at | timestamptz | | ☐ | | ☐ | When used; null = still pending |
| invitations | invited_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Admin who issued the invitation |
| invitations | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| customer_addresses | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Address identifier |
| customer_addresses | customer_id | uuid | NOT NULL, cascade delete | ☐ | customers(id) | ☑ | Customer this address belongs to |
| customer_addresses | kind | customer_address_kind | NOT NULL | ☐ | | ☑ | Shipping or billing; unique with customer_id |
| customer_addresses | address_line_1 | text | NOT NULL, non-blank check | ☐ | | ☐ | Street address line 1 |
| customer_addresses | address_line_2 | text | | ☐ | | ☐ | Street address line 2 |
| customer_addresses | city | text | | ☐ | | ☐ | City |
| customer_addresses | state | text | | ☐ | | ☐ | State/province |
| customer_addresses | postal_code | text | | ☐ | | ☐ | ZIP/postal code |
| customer_addresses | region_id | uuid | on delete set null | ☐ | regions(id) | ☑ | Destination region, which decides the shipping options (C4) |
| customer_addresses | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that recorded the address |
| customer_addresses | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| customer_addresses | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| product_flavors | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Flavor identifier |
| product_flavors | name | text | NOT NULL, unique, non-blank check | ☐ | | ☑ | Flavor name, maintained by an administrator |
| product_flavors | description | text | | ☐ | | ☐ | Free-form description |
| product_flavors | sort_order | integer | NOT NULL, default 0 | ☐ | | ☐ | Display order in the maintained list |
| product_flavors | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Inactive values are retired but not deleted |
| product_flavors | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that added the value |
| product_flavors | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| product_flavors | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| container_sizes | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Container size identifier |
| container_sizes | name | text | NOT NULL, unique, non-blank check | ☐ | | ☑ | Container/package size, maintained by an administrator |
| container_sizes | description | text | | ☐ | | ☐ | Free-form description |
| container_sizes | sort_order | integer | NOT NULL, default 0 | ☐ | | ☐ | Display order in the maintained list |
| container_sizes | is_active | boolean | NOT NULL, default true | ☐ | | ☐ | Inactive values are retired but not deleted |
| container_sizes | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that added the value |
| container_sizes | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| container_sizes | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| planned_receipts | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Planned receipt identifier |
| planned_receipts | inventory_item_id | uuid | NOT NULL, on delete restrict | ☐ | inventory_items(id) | ☑ | Item the receipt is for |
| planned_receipts | expected_date | date | NOT NULL | ☐ | | ☑ | Date the stock is expected to arrive (INV-003) |
| planned_receipts | expected_quantity | integer | NOT NULL, > 0 | ☐ | | ☐ | Units expected |
| planned_receipts | received_quantity | integer | | ☐ | | ☐ | Units actually received; null until converted |
| planned_receipts | status | planned_receipt_status | NOT NULL, default `planned` | ☐ | | ☑ | Planned, received or cancelled |
| planned_receipts | received_at | timestamptz | | ☐ | | ☐ | When the receipt was converted to actual stock |
| planned_receipts | notes | text | | ☐ | | ☐ | Free-form notes |
| planned_receipts | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that scheduled the receipt |
| planned_receipts | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| planned_receipts | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| inventory_movements | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Movement identifier |
| inventory_movements | inventory_item_id | uuid | NOT NULL, on delete restrict | ☐ | inventory_items(id) | ☑ | Item whose stock changed |
| inventory_movements | movement_type | inventory_movement_type | NOT NULL | ☐ | | ☑ | Receipt, shipment or adjustment |
| inventory_movements | quantity_delta | integer | NOT NULL, ≠ 0 | ☐ | | ☐ | Signed change in stock; sign follows the movement type |
| inventory_movements | disposition | inventory_disposition | | ☐ | | ☐ | Shipped, defective or spoilage — why the stock left |
| inventory_movements | order_id | uuid | on delete restrict | ☐ | orders(id) | ☑ | Order a shipped disposition belongs to |
| inventory_movements | planned_receipt_id | uuid | on delete set null | ☐ | planned_receipts(id) | ☑ | Planned receipt this movement converted |
| inventory_movements | notes | text | | ☐ | | ☐ | Free-form notes |
| inventory_movements | occurred_at | timestamptz | NOT NULL, default now() | ☐ | | ☑ | When the movement happened (GEN-006) |
| inventory_movements | created_by | uuid | on delete set null | ☐ | profiles(id) | ☑ | Profile that made the change (GEN-006) |
| inventory_movements | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |

#### Relationships

| Parent table | Child table | Cardinality | Foreign key | Description |
|---|---|---|---|---|
| organizations | profiles | 1:N | profiles.org_id → organizations(id) on delete restrict | Every account belongs to one customer organization |
| organizations | customers / orders / shipments / trouble_tickets | 1:N | `<table>`.org_id → organizations(id) on delete restrict | Org-owned records; API-layer queries scope both roles to own-org rows |
| organizations | invitations | 1:N | invitations.org_id → organizations(id) on delete cascade | Accepted invitations create accounts in the inviting org |
| profiles | invitations | 1:N | invitations.invited_by → profiles(id) | Admin who issued each invitation |
| users | profiles | 1:1 | profiles.id → users(id) on delete cascade | Profile inserted in the same transaction as the user (seed or invitation acceptance) |
| profiles | customers | 1:N | customers.created_by → profiles(id) | Audit trail of who created each customer |
| profiles | inventory_items | 1:N | inventory_items.created_by → profiles(id) | Audit trail of who created each item |
| profiles | orders | 1:N | orders.created_by → profiles(id) | Audit trail of who entered each order |
| profiles | shipment_events | 1:N | shipment_events.created_by → profiles(id) | Audit trail of who logged each event |
| profiles | trouble_tickets | 1:N | trouble_tickets.created_by / assigned_to → profiles(id) | Ticket opener and assignee |
| customers | orders | 1:N | orders.customer_id → customers(id) | A customer places many orders; deletion restricted while orders exist |
| orders | order_items | 1:N | order_items.order_id → orders(id) | Orders contain many line items; delete order → delete its lines |
| inventory_items | order_items | 1:N | order_items.inventory_item_id → inventory_items(id) | An item appears on many order lines; deletion restricted while referenced |
| orders | shipments | 1:N | shipments.order_id → orders(id) | An order can have many shipments |
| shipments | shipment_events | 1:N | shipment_events.shipment_id → shipments(id) | Append-only progress history per shipment |
| orders | trouble_tickets | 1:N | trouble_tickets.order_id → orders(id) | Tickets may reference an order; reference cleared if order deleted |
| shipments | trouble_tickets | 1:N | trouble_tickets.shipment_id → shipments(id) | Tickets may reference a shipment; reference cleared if shipment deleted |
| customers | customer_addresses | 1:1 | customer_addresses.customer_id → customers(id) on delete cascade | One shipping and one billing address per customer (ORD-002) |
| product_flavors | inventory_items | 1:N | inventory_items.flavor_id → product_flavors(id) on delete restrict | Products are sold under a maintained flavor |
| container_sizes | inventory_items | 1:N | inventory_items.container_size_id → container_sizes(id) on delete restrict | Products come in a maintained container/package size |
| inventory_items | planned_receipts | 1:N | planned_receipts.inventory_item_id → inventory_items(id) on delete restrict | The receipt schedule, per item |
| inventory_items | inventory_movements | 1:N | inventory_movements.inventory_item_id → inventory_items(id) on delete restrict | Append-only stock history; deletion restricted while history exists |
| planned_receipts | inventory_movements | 1:N | inventory_movements.planned_receipt_id → planned_receipts(id) on delete set null | Links the receipt movement to the schedule row it converted |
| orders | inventory_movements | 1:N | inventory_movements.order_id → orders(id) on delete restrict | A shipped disposition names its order; deletion restricted so the history survives |

### 7.c. Requirements-to-Architecture Mapping

[requirements-architecture-mapping.pdf](https://github.com/user-attachments/files/34155120/requirements-architecture-mapping.pdf)


> Maintain the complete mapping in the separate requirements matrix/repository.

**Requirements matrix link:** [[Requirements Traceability Matrix]]

### 7.d. User Interface Prototype

<!-- Embed UI sketches, wireframes, mockups, or screenshots below. -->

![[homesketch.jpg]]

**Design notes:**

Home-page sketch by Matthew Guiao (commit `b01b0dc`, file `ui-sketches/homesketch.jpg`). This mockup is the prototype overview because it defines the app shell shared by every screen — the persistent main navigation bar (logo, home, shipping and tracking, administrator access, profile icon), the landing hero content, and the overall design direction (simple, non-intrusive layout with a 90s/Y2K-inspired look). It also notes that background styling varies page to page to help users orient, and that admin-only controls appear only for administrator accounts.

The remaining sketches in `ui-sketches/` cover individual pages in the same style: `logincreateaccountsketch.jpg` (login/create-account form), `orderssketch.jpg` (order cards with active/cancelled/complete states), `specificorderssketch.jpg` and `specificorderssketch_cancelled.jpg` (order detail views), and `accountinformationsketch.jpg` (profile, password change, and delivery addresses).


### 7.e. Detailed Design

<!-- Add component details, class diagrams, sequence diagrams, algorithms, API contracts, and other implementation-level decisions. -->

#### Backend order logic module (`backend/order_logic.py`)

*(C3 sub-issue #34; added 12/02/26.)* A framework-free module of pure functions: no Flask, no database, no auth, so the C3 routes can call it inside their transactions and the rules can be unit-tested without the DB seam.

| Function | Purpose | Requirement(s) |
|---|---|---|
| `derive_line_fulfillment` | Per order line: shipped vs. ordered quantity → `unshipped` / `partial` / `full`; remaining quantity clamped at 0 | REQ-006, REQ-008 |
| `sync_reservations_on_box_change` | Adjusts `quantity_committed` by the exact per-line delta between prior and new `shipment_box_items`; raises `INVALID_ORDER_ITEM` / `INVALID_SHIPPED_QUANTITY` (422) and `INSUFFICIENT_COMMITTED_STOCK` (409) | REQ-007, REQ-008 |
| `sum_incurred_shipping` | Sums `shipments.shipping_cost` (fallback: box costs); client-supplied costs are never used | REQ-008, DEC-021 |
| `apply_ord_014_post_shipment_billing` | On modify/cancel of an order with shipped activity, bills incurred shipping and records `shipping_adjustment_amount` (charge or refund) | ORD-014, DEC-007 interim |
| `sync_payment_date_to_shipments` | Records the order payment date and sets `payment_received_at` on all its shipments so the 30-day retention trigger can age them out | ORD-015, SHP-011 |
| `teardown_order_respecting_retention` | Maps the retention guard's SQLSTATE `ICE01` to `SHIPMENT_RETENTION_HOLD` (409); re-raises anything else | SHP-011 |
| `build_orders_response_for_shipments` | Builds the read-only `GET /api/orders` shape (items, customer, shipping totals, frozen destinations) without mutating customer addresses | GEN-030 |

Errors use one exception type, `OrderC4IntegrationError(code, message, status_code)`, so routes can translate failures to JSON uniformly. **Update 12/02/26 (C3):** the module is now wired into `app.py` — the order routes call it inside their transactions, and it also carries the C3 rules (`ORDER_LIMITS` / `check_order_limit`, `compute_order_totals`, `plan_reservations`, `derive_order_status`). The shipment route consumes reservations through `_consume_reservations_for_shipment` in `app.py`, which reads the reservation rows rather than the pure helper, so an order created before C3 (no reservation row) can still ship.

#### UI stack — shadcn/ui + Tailwind CSS v4

The frontend uses **Tailwind CSS v4** with **shadcn/ui** components (on Base UI primitives). Components (`Button`, `Card`, `Input`, `Label`) are copied into the repo under `frontend/src/components/ui/` and styled by design tokens (`--background`, `--foreground`, etc.) defined in `frontend/src/index.css`, so the team owns and can modify the source rather than depending on an external component library. Login and signup pages were built against this stack first, and new pages should match it. Note: Base UI's `Button` does not support `asChild` — links styled as buttons use `buttonVariants()` as their `className` instead.

#### Frontend component structure

- `App.jsx` — route table in two groups: public (`/`, `/login`, `/accept-invite`, `/onboarding`; `/signup` redirects to `/login` — signup retired per DEC-003) and a protected layout route rendering `AppLayout` (`/dashboard`, `/customers`, `/orders`, `/inventory`, `/shipments`, `/trouble-tickets`, `/invitations`, `/account`); unknown paths redirect to `/`.
- `AppLayout.jsx` — sidebar shell holding a single `NAV_ITEMS` array (label, path, icon, optional `adminOnly`), active-link styling, a session guard (`useSessionGuard`: expiry check on a 15s interval, activity listeners feeding the shared idle timer, `storage`-event sync across tabs), sign-out (calls `POST /api/logout` server-side before clearing locally), and the **`IdleTimeoutBadge`** — a fixed top-right overlay showing the auto-sign-out countdown (reads the shared last-activity key each tick, follows other tabs' activity, warning styling under 60s remaining, `role="timer"`). `adminOnly` entries (Invitations) render only for admins — presentation only, the backend enforces the role regardless. Adding a page = one `NAV_ITEMS` entry + one `<Route>`.
- `lib/auth.js` — session helpers over `localStorage` under the key `ice-track.session`; stores `{ user, session }` as returned by the API (`user` now carries `role` and `org {id, name}`); expiry-aware `isSessionActive()` (expired sessions are cleared on read), `currentUser()`/`isAdmin()` role helpers, and a shared `ice-track.lastActivity` key implementing the one cross-tab idle timer (DEC-004).
- `lib/session.js` — pure `isExpired`/`isIdle` helpers (clock-injected, unit-tested with vitest fake timers); `IDLE_TIMEOUT_MS` = 5 minutes (DEC-004).
- `lib/api.js` — `apiFetch(url, options)`: attaches `Authorization: Bearer <token>`; on 401 clears the session and redirects to `/login?reason=expired`; on a 403 "Account is deactivated" clears the session and redirects to `/login?reason=deactivated` (other 403s pass through for the page to surface). New data pages should use it instead of raw `fetch`.
- `pages/AcceptInvite.jsx` — public invitation-acceptance page (replaces `Signup.jsx`): takes the single-use token from the query string, collects full name + password, POSTs to the accept endpoint, and signs in on 201; used/expired/unknown tokens show the server error plus a pointer back to the administrator.
- `pages/InviteUsers.jsx` — admin-only invitation management: create form (email + role), a copy-to-clipboard one-time invite link (the raw token is shown exactly once), and the org's invitation history with pending/used/expired status.
- `lib/customers-api.js` — customer data access (`listCustomers`, `getCustomer`, `createCustomer`, `updateCustomer`, `deleteCustomer`) over `apiFetch`, plus the flat form ↔ nested `shipping_address`/`billing_address` mapping and the shared client-side validation. `CUSTOMER_STATUS_HELP` holds the status description shown under the form control.
- `pages/Customers.jsx` — org-scoped customer list with debounced server-side search (the DEC-020 syntax is shown inline); the Add button is hidden for members.
- `pages/CustomerNew.jsx` — admin-only create form (contact, shipping, billing with "same as shipping", notes); validates, POSTs, and redirects to the new detail page.
- `pages/CustomerDetail.jsx` — loads one customer and shows contact plus both addresses; admin-only inline edit (with validation) and delete (confirm; surfaces the 409 when orders reference the customer). Related orders/tickets stay empty states until C3/C5.
- `lib/shipments-api.js` — shipment data access (`listShipments`, `getShipment`, `listOrders`, `createShipment`, `updateShipment`, `addShipmentEvent`, `recordLossDamage`) and the three report fetchers, over `apiFetch`, plus the shipment form ↔ payload mapping and the client-side validation.
- `lib/shipping-catalog-api.js` — the maintained shipping catalogue (`listRegions`, `listMethods`, `listVendors`, `listRates`, `getShippingOptions`) and the admin CRUD calls, over `apiFetch`.
- `pages/Shipments.jsx` — org-scoped shipment list with the SHP-007 filters (customer glob search, destination city, status, ship-date and expected-delivery ranges); the Add button is hidden for members.
- `pages/ShipmentNew.jsx` — admin-only create form: pick an order, see its lines, then add boxes with a method, a vendor and the quantities each box carries. The method and vendor lists hold only the options valid for the destination region.
- `pages/ShipmentDetail.jsx` — the shipment's boxes (per-box method, vendor and cost), the **activity history** over `shipment_events` (NB-004), its lost/damaged records with their ticket links, the reshipment lineage, and the admin actions (status changes, appending an entry, recording a loss/damage).
- `pages/ShipmentReports.jsx` — the three shipment-status reports as tables (SHP-012/013/014); the print facility lands with C6.
- `pages/ShippingSettings.jsx` — admin-only maintenance of the regions, methods, vendors and rates.

#### API contract (Flask, `backend/app.py`)

*(Updated 12/01/26 for the local-Postgres migration; updated again 12/01/26 for B1 — RBAC + invitation flow; updated 12/02/26 for C2 — customers and C4 — shipments; updated 12/02/26 for C3 — order entry.)*

| Endpoint | Request | Success | Errors |
|---|---|---|---|
| `GET /api/health` | — | 200 `{"status":"ok"}` | — |
| `POST /api/login` | `{email, password}` | 200 `{message, user:{id,email,role,org:{id,name}}, session:{access_token, expires_at, token_type}}` | 400 validation · 401 invalid credentials · 401 deactivated account · 502 unexpected · 503 database unreachable |
| `POST /api/signup` | any | — | **410** — retired (DEC-003); "Signup is by invitation only" |
| `POST /api/logout` | `Authorization: Bearer <token>` | 204 (idempotent; session row revoked + in-memory `revoked_tokens` fast path) | 401 missing/malformed Bearer |
| `GET /api/inventory` | `Authorization: Bearer <token>` | 200 `{"data":[...]}` from `inventory_items` (`unit_price` cast to float8 for JSON) — both roles | 401 missing/malformed, unknown/expired/revoked token, or idle timeout · 403 deactivated/not-configured account · 500 query failed · 503 database unreachable |
| `POST /api/invitations` | Bearer + `{email, role}` (admin only) | 201 `{message, invitation, invite_url}` — `invite_url` carries the raw token exactly once; the DB stores only its SHA-256 hash; `org_id` is always the caller's own org | 400 blank email / role not member·admin · 401 unauthenticated · 403 non-admin · 409 duplicate pending invite · 502/503 |
| `GET /api/invitations` | Bearer (admin only) | 200 `{"data":[...]}` — own-org invitations, newest first | 401 · 403 non-admin · 503 |
| `POST /api/invitations/<token>/accept` | `{full_name, password}` (public) | 201 `{message, user:{...role, org}, session}` — account created with the invited role + org; invitation marked used in the same transaction | 400 blank name / short password · 404 unknown token · 410 used or expired · 409 email already has an account · 502/503 |
| `GET /api/customers` | Bearer; optional `?search=` | 200 `{"data":[...]}` — own-org customers ordered by name, with nested `shipping_address`/`billing_address`; `search` applies the DEC-020 glob (`*`/`?`) via `ILIKE` across name/email/phone | 401 · 403 deactivated/not-configured · 500 · 503 |
| `GET /api/customers/<id>` | Bearer | 200 `{"data":{...}}` — one own-org customer with both addresses | 401 · 403 · 404 unknown or other-org · 503 |
| `POST /api/customers` | Bearer + `{name, email?, phone?, status?, notes?, shipping_address, billing_address?}` (admin only) | 201 `{message, data}` — customer + both address rows in one transaction; `org_id`/`created_by` come from the session; billing copies shipping when omitted | 400 missing name / missing shipping line 1 / bad status / bad email · 401 · 403 non-admin · 502/503 |
| `PUT /api/customers/<id>` | same body as create (admin only) | 200 `{message, data}` — updates the customer and upserts both address rows | 400 · 401 · 403 · 404 unknown or other-org · 502/503 |
| `DELETE /api/customers/<id>` | Bearer (admin only) | 204 — hard delete; address rows cascade | 401 · 403 · 404 unknown or other-org · 409 orders reference the customer · 502/503 |
| `GET /api/orders` | Bearer | 200 `{"data":[...]}` — own-org orders with `items[]` (the C4 shipment form's shape), rich `order_items` (flavor/size, fulfillment), customer, dates, totals, payment dates and frozen destinations | 401 · 403 · 500 · 503 |
| `GET /api/orders/<id>` | Bearer | 200 `{"data":{...}}` — one order with lines, addresses, payments, shipments and the derived status | 401 · 403 · 404 unknown or other-org · 503 |
| `POST /api/orders` | Bearer + `{customer_id, lines:[{inventory_item_id, quantity}], requested_shipping_type?, requested_receipt_date?, expected_ship_date?, notes?}` (both roles) | 201 `{message, data}` — order, lines and reservations in one transaction; the server prices the lines and ignores a client price/total; the full quantity is reserved atomically (ORD-006/010) | 400 no/invalid lines, an incomplete customer, or a total over the status limit · 401 · 404 unknown customer · 409 insufficient inventory (`shortage[]` with available quantity and expected date) · 502/503 |
| `PATCH /api/orders/<id>` | Bearer + metadata and/or `lines` (admin only) | 200 `{message, data}` — metadata edits anytime; line edits only before shipment; a post-shipment edit bills the incurred shipping (ORD-014) | 400 limit/validation · 401 · 403 non-admin · 404 · 409 line change after shipment or a cancelled order · 502/503 |
| `POST /api/orders/<id>/cancel` | Bearer (admin only) | 200 `{message, data}` — releases reservations and restores committed stock; bills incurred shipping if shipped (GEN-031/032, ORD-014) | 401 · 403 non-admin · 404 · 409 already cancelled · 502/503 |
| `POST /api/orders/<id>/payments` | Bearer + `{received_on, amount, notes?}` (admin only) | 201 `{message, data}` — records the payment and mirrors the latest date to the order and its shipments (ORD-015) | 400 missing/invalid date or a negative amount · 401 · 403 non-admin · 404 · 502/503 |
| `POST /api/orders/availability` | Bearer + `{lines:[{inventory_item_id, quantity}]}` | 200 `{"data":[{inventory_item_id, requested_quantity, available_quantity, sufficient, expected_date}]}` — read-only stock check (ORD-008/009) | 400 no/invalid lines · 401 · 500 · 503 |
| `POST /api/orders/shortage-ticket` | Bearer + `{customer_id, lines, description?}` | 201 `{message, data}` — a user-requested trouble ticket when stock is short (ORD-011) | 400 missing customer or lines · 401 · 502/503 |
| `GET /api/shipments` | Bearer; optional `?customer=&city=&address=&status=&shipped_from=&shipped_to=&expected_from=&expected_to=` | 200 `{"data":[...]}` — own-org shipments with the order, customer, box count and destination; `customer` applies the DEC-020 glob to the customer's name (SHP-007) | 401 · 403 · 500 · 503 |
| `GET /api/shipments/<id>` | Bearer | 200 `{"data":{...}}` — one own-org shipment with its boxes, activity history and loss/damage records | 401 · 403 · 404 unknown or other-org · 503 |
| `POST /api/shipments` | Bearer + `{order_id, boxes:[{shipping_method_id, shipping_vendor_id, items:[{order_item_id, quantity}], notes?}], carrier?, tracking_number?, estimated_delivery_date?, reshipment_of_shipment_id?}` (admin only) | 201 `{message, data}` — shipment, boxes and box items in one transaction, plus the first activity-history row; the cost is derived from the rate, never from the client | 400 missing order/box/method/vendor/line, a method and vendor whose types disagree, a method or vendor invalid for the destination region, no maintained rate, or a quantity above what the order line has left · 401 · 403 non-admin · 404 unknown or other-org order · 409 duplicate tracking number · 502/503 |
| `PUT /api/shipments/<id>` | Bearer + `{status?, tracking_number?, carrier?, estimated_delivery_date?, notes?}` | 200 `{message}` — the status change also appends a shipment event (NB-004) | 400 an invalid status or an invalid transition (the message names the allowed next statuses) · 401 · 403 a member changing anything other than an acknowledgement · 404 unknown or other-org · 409 duplicate tracking number · 502/503 |
| `POST /api/shipments/<id>/events` | Bearer + `{status?, location?, notes?}` | 201 `{message, data}` — an entry in the activity history | 400 an empty event · 401 · 403 a member posting a status event · 404 unknown or other-org · 502/503 |
| `POST /api/shipments/<id>/loss-damage` | Bearer + `{problem_type, description, shipping_vendor_id, cost, shipment_box_id?}` (admin only) | 201 `{message, data}` — the loss/damage record and the trouble ticket it raises, in one transaction (SHP-008/009) | 400 an incomplete record · 401 · 403 non-admin · 404 unknown or other-org shipment, or an unknown vendor · 502/503 |
| `GET /api/shipping/regions` | Bearer | 200 `{"data":[...]}` — the global destination-region list | 401 · 403 · 500 · 503 |
| `POST/PUT/DELETE /api/shipping/regions` | Bearer (admin only) | 201/200/204 — the maintained region list | 400 a blank name · 401 · 403 · 409 a duplicate name · 502/503 |
| `GET /api/shipping/methods` | Bearer | 200 `{"data":[...]}` — the organization's shipping methods | 401 · 403 · 500 · 503 |
| `POST/PUT/DELETE /api/shipping/methods` | Bearer (admin only) | 201/200/204 — the maintained methods | 400 a blank name, type or region · 401 · 403 · 409 a duplicate name · 404 an unknown region · 502/503 |
| `GET /api/shipping/vendors` | Bearer | 200 `{"data":[...]}` — the organization's shipping vendors | 401 · 403 · 500 · 503 |
| `POST/PUT/DELETE /api/shipping/vendors` | Bearer (admin only) | 201/200/204 — the maintained vendors | 400 a blank name, type or region, or a rating outside preferred/ok/poor · 401 · 403 · 409 a duplicate name · 404 an unknown region · 502/503 |
| `GET /api/shipping/rates` | Bearer | 200 `{"data":[...]}` — the organization's shipping rates | 401 · 403 · 500 · 503 |
| `POST/PUT/DELETE /api/shipping/rates` | Bearer (admin only) | 201/200/204 — the maintained rates | 400 an incomplete rate · 401 · 403 · 409 a duplicate rate · 404 an unknown vendor, method or region · 502/503 |
| `GET /api/shipping/options` | Bearer; optional `?customer_id=&region_id=` | 200 `{"data":[...],"region_id":...}` — the methods and authorized vendors valid for the destination region; the region comes from the customer's shipping address when `customer_id` is given (SHP-004/005/006) | 401 · 403 · 500 · 503 |
| `GET /api/reports/shipments/ready-to-ship` | Bearer | 200 `{"data":[...]}` — active orders ready for shipment with no shipment yet (SHP-012) | 401 · 403 · 500 · 503 |
| `GET /api/reports/shipments/shipped-not-delivered` | Bearer; optional `?shipped_from=&shipped_to=` | 200 `{"data":[...]}` — shipments in `shipped`/`in_transit`/`delayed` that are not delivered (SHP-013) | 401 · 403 · 500 · 503 |
| `GET /api/reports/shipments/lost-damaged` | Bearer; optional `?from=&to=` | 200 `{"data":[...],"summary":{...}}` — the lost/damaged shipments in the period, with counts and total cost per problem type (SHP-014) | 400 a reversed period · 401 · 403 · 500 · 503 |

Route pattern: validate input → query via the `db` seam → JSON response with explicit status code; failures map to friendly messages (`UniqueViolation` → 409, `psycopg.OperationalError` → 503 "Database is unavailable"). Data endpoints are wrapped in a `login_required` decorator that resolves the Bearer token against the local `sessions` table (expiry + revocation checked locally — no network call), enforces the DEC-004 idle timeout, then loads the caller's profile (role, org, `is_active`) **per request** — a missing profile is denied by default (403), a deactivated account is barred (403), and role changes take effect on the next request with no stale caching. Admin-only endpoints stack `@require_role("admin")` after `@login_required` (403 otherwise, GEN-005); org-scoped queries filter on `g.user["org_id"]`. Browser origins are restricted to the comma-separated `CORS_ORIGINS` allowlist (default: the Vite dev server). Customer search translates the documented glob (`*`/`?`) into a bound `ILIKE` pattern and escapes literal `%`/`_`/`\` (DEC-020); customer writes are admin-only and org-scoped, and a delete that would orphan orders maps the FK violation to 409.

#### Authentication and account lifecycle

*(Updated 12/01/26 — self-managed auth; Supabase Auth no longer involved. Updated again 12/01/26, B1 — invitation-only account creation and per-request role enforcement.)*

1. **Account creation (invitation only, DEC-003)**: an org admin creates an invitation (`POST /api/invitations`, admin-only); the raw single-use token is returned once and only its SHA-256 hash is stored. The invitee opens `/accept-invite?token=...`, sets name + password; the backend inserts `users` + `profiles` (with the invited role and org) and marks the invitation used, all in one transaction, then issues a session. The first admin is seeded (`backend/db/seed_dev.py`), never invited. Open signup returns 410.
2. **Login**: email lookup + `bcrypt.checkpw`; wrong password or unknown email both return 401 "Invalid email or password"; a deactivated account with correct credentials returns 401 "Account is deactivated". A fresh login seeds the idle timer.
3. **Authenticated requests**: frontend sends `Authorization: Bearer <token>` (via `apiFetch`); `login_required` resolves the token against `sessions` (expiry, revocation), enforces the 5-minute idle timeout, then loads the profile — role, org, `is_active` — so role changes and deactivation take effect on the very next request (GEN-005).
4. **Role enforcement**: `require_role` stacks after `login_required` for admin-only endpoints (403 for members and unknown roles, deny-by-default); org-scoped data queries filter on `g.user["org_id"]` per the DEC-002 matrix.
5. **Logout**: `POST /api/logout` marks the session row revoked (durable across restarts) and clears the in-memory fast path; the frontend then clears `localStorage` and redirects.
6. **Expiry (no refresh)**: when `expires_at` passes, the session is treated as signed out and the user signs in again — the A2 decision (refresh endpoint deferred); `isSessionActive()` clears expired sessions on read. A 403 "Account is deactivated" also ends the client session.
7. Frontend stores the `{user, session}` block in `localStorage` (user carries `role` + `org`) and routes to `/dashboard`; `AppLayout` guards protected routes client-side with the session guard + countdown badge, and `isAdmin()` hides admin-only UI (presentation only — the backend enforces regardless).

### 7.f. Informal Design Notes

- **(12/01/26) Why we left Supabase**: the cloud project was paused and the team lost account access, blocking all development. DEC-005 migrated to local Postgres; the former admin-API-signup and email-confirmation workarounds below are historical.
- **(12/01/26, B1) Roles live in the profile, not the token**: the session token stays an opaque string with no role claim — `login_required` re-reads `profiles` on every protected request, so promoting/demoting/deactivating an account takes effect on that user's next request with no token reissue. The frontend's `isAdmin()` only drives what the UI shows; every admin endpoint re-checks server-side.
- **(12/01/26, B1) Invitation tokens are stored hashed** (SHA-256): a DB leak yields no usable invite links, and verification stays a cheap one-way hash — the 256-bit random token means bcrypt is unnecessary here (unlike passwords). The raw token appears exactly once, in the create-invitation response, so the admin UI renders it as a copy-to-clipboard link (no email infra exists).
- **(12/01/26, B1) No super admin, by decision**: the DEC-002 revision makes `admin` an *org* admin — the top of the hierarchy. Both roles see only their own org's records; global inventory is readable by everyone and writable by any org admin. The out-of-band org-provisioning link (new org + first admin) is deferred; dev bootstrap is `backend/db/seed_dev.py`.
- **Honest error mapping** (retained principle): login distinguishes "invalid credentials" (401) from other failures instead of masking everything; under local auth the "email not confirmed" distinction disappeared because there is no email confirmation.
- **Sessions live in `localStorage`** (`ice-track.session`): no refresh endpoint by decision (A2) — expired tokens are treated as signed out and the user signs in again; expiry is enforced client-side (`isSessionActive`) and server-side (`sessions.expires_at`). httpOnly cookies remain a possible hardening step (§9 open item).
- **Data endpoints require a valid session token** (commit `61f872e`, 11/22/26; reworked 12/01/26): `login_required` in `app.py` returns 401 on a missing/malformed `Authorization` header and resolves the Bearer token against the local `sessions` table — expiry and revocation are checked locally with no network call. The verified user lands on `flask.g` for the upcoming role checks (D1).
- **CORS is no longer wide open**: `CORS_ORIGINS` (comma-separated) restricts browser origins, defaulting to the Vite dev server (`http://localhost:5173`, `http://127.0.0.1:5173`); unlisted origins get no `Access-Control-Allow-Origin` header.
- **Known mismatch (resolved)**: `/api/inventory` used to query a table named `Inventory`, but the schema defines `inventory_items` — fixed in commit `61f872e`; unit tests now assert the query targets `inventory_items` so the mismatch cannot return.
- **Backend env vars**: `DATABASE_URL` (local Postgres), `SESSION_IDLE_TIMEOUT` (seconds, default 300 — the DEC-004 default; the admin-facing control is REQ-010), `CORS_ORIGINS`. The Supabase env vars are gone.
- **Session lifecycle (A2, 12/01/26)**: 5-minute idle timeout (DEC-004) enforced in `login_required` via an in-memory `last_activity` map keyed by user id (single-process Flask; restarts never force logouts — missing entries are treated as active). Logout revocation is durable in `sessions.revoked_at`, with an in-memory `revoked_tokens` set as an immediate fast path. The frontend adds a shared cross-tab timer (`ice-track.lastActivity`) and a top-right auto-sign-out countdown badge.
- **Route renames**: original flat routes (`OrderEntry`, `ShipmentTracking`, …) were renamed (`Orders`, `Shipments`, …) when the protected shell landed — old paths 404 → redirect to `/`.
- **Legacy template CSS removed**: the Vite starter's unlayered `h1`/`#root` rules were overriding Tailwind utilities; `index.css` now contains only shadcn tokens + theme, and the unused `App.css` was deleted.
- **Landing page (`/`) received final artwork (PR #47)** — the ice-cream truck hero replaced the placeholder, and the sign-in page was restyled with the split-screen ice-cream artwork (PR #49). The "placeholder" note from the initial delivery is superseded.
- **Shipment page duplication risk**: Alex's draft (`Alex---Shipment-Tracking-page` branch) builds its own navbar/order-card styling; when merging, it should be rebased onto the shadcn/Tailwind shell and `NAV_ITEMS` instead of introducing a second navigation.

### 7.g. Design Review Notes *(Optional)*

- [x] Top-level design review completed (final delivery audit, 12/03/26)
- [x] Detailed design review completed (final delivery audit, 12/03/26)

| Date | Review type | Participants | Findings | Action items | Owner | Status |
|---|---|---|---|---|---|---|
| 12/03/26 | Top-level: three-tier architecture, module boundaries, requirement-to-architecture mapping | Aaron | The React → Flask → Postgres split is sound and matches the design in §7.a; business rules live in pure logic modules and one Blueprint; the schema (32 tables, 81 FKs, 13 enums) covers every class structure. Architecture does not block any requirement. | Keep the layer split; extract the remaining route groups from `app.py` into Blueprints. | Aaron | Accepted |
| 12/03/26 | Detailed: order, inventory, shipment, ticket data models and screens | Aaron | The data models are complete and well constrained (atomic reservations, append-only ledgers, retention trigger, org scoping). The gaps are at the screen/API edge: no inventory write surface, shipment lifecycle timestamps unwritten, reshipment/catalogue edit controls missing. | Build the inventory maintenance API/screens (R-012/R-013); stamp `shipped_at`/`delivered_at` and fix readiness (R-014); wire reshipment/catalogue edit (R-015). | Aaron | Open — tracked in §9 |

---

## 8. Code and Test

### 8.a. Code Review Notes *(Optional)*

Final delivery audit, 12/03/26, `main` @ `03eb5ec`. Review method: read the route table, business-logic modules, migrations and every page; exercise the running stack; trace each class requirement to code. This is the review that produced §6.b and §9.

| Date | Component / change | Reviewer(s) | Findings | Action items | Status |
|---|---|---|---|---|---|
| 12/03/26 | `backend/app.py` (4,800-line API) + `ticket_routes.py` | Aaron | Route style is consistent (validate → query → explicit JSON status; 401/403/409/503 mapped honestly); every data route stacks `login_required`, admin routes add `require_role`; org scoping is applied per query. **Finding:** the monolith makes module replacement harder than GEN-015 claims; `ticket_routes.register()` is the one good extraction pattern. | Extract orders/shipments/inventory/customers into Blueprints mirroring `ticket_routes.py`. | Open (R-019 adjacent) |
| 12/03/26 | Order service (`app.py` order routes + `order_logic.py`) | Aaron | Server-computed totals, atomic conditional reservation, post-shipment billing and payment sync are correct and well tested (469 order tests). **Finding:** modifying an order checks the status limit against the subtotal, not subtotal + incurred shipping; cancelling a partially shipped order sets `total_amount` to shipping only, dropping the shipped-goods subtotal. | Align the modify limit with the total; decide the cancel-after-partial-shipment billing policy with the client. | Open (R-016) |
| 12/03/26 | Inventory routes + schema | Aaron | The ledger, dispositions, reservations and `receive_planned_receipt()` are well designed and correctly wired to tickets. **Finding:** there is no write surface — only `GET /api/inventory` and `POST /api/inventory/<id>/removals`; no item create/retire, planned-receipt conversion, committed-stock display or movement-log read. | Build the inventory write/maintenance API + screens (R-012). | Open — highest priority |
| 12/03/26 | Shipment service (`app.py` shipment routes + `shipment_logic.py`) | Aaron | Boxes, catalogue scoping, rate-derived cost, loss/damage ticket and retention trigger are correct. **Finding:** `shipped_at`/`delivered_at` are read everywhere but never written by the API; the event route bypasses the transition table; the ready-to-ship report filters an order status nothing reaches; reshipment and catalogue edit have no UI. | Stamp timestamps on transitions; fix readiness; wire the reshipment selector and catalogue update (R-014/R-015). | Open |
| 12/03/26 | Frontend pages/components | Aaron | Consistent use of `apiFetch`, `ScreenHelp`, `FormField` and `PrintButton`; member-safe controls; accessible labels and `aria` usage. **Finding:** print/help/message coverage is not universal; several forms have no draft restoration on cancel. | Extend the shared components; add a standard message component (R-017). | Open |
| 12/03/26 | Migrations `01`–`10` | Aaron | Forward/rollback pairs, scratch-DB harness, constraints and indexes are sound; the ledger/trigger design prevents counter drift. **Finding:** `ticket_status_history`, `order_items` and `shipment_box_items` lack an actor column (GEN-006); one lost/damaged date filter compares a timestamptz to midnight. | Add actor columns and fix range ends (R-020). | Open |

### 8.b. Unit Test Plan

Test suite: `backend/tests/` (pytest) — `test_login.py`, `test_signup.py`, `test_inventory.py`, `test_logout.py`, `test_idle_timeout.py`, `test_rbac.py`, `test_invitations.py`, `test_customers.py`, `test_customers_search.py`, `test_c1_schema.py`. Run with `cd backend && source env/bin/activate && python -m pytest tests/ -v`. The database seam is monkeypatched (`fake_db` fixture in `conftest.py` — a SQL-keyword router returning canned rows, with an `auth` fixture factory for admin/member callers), so no `.env` or live database is required. The one exception is `test_c1_schema.py` (added 12/02/26 with ticket C1): it applies the schema migrations against a **real** Postgres and is therefore skipped unless `TEST_DATABASE_URL` points at a throwaway database — the default run is offline and stays green. It is the pytest front end to the same assertions documented as IT-007–IT-012 in §8.e. The frontend has a small vitest suite (`cd frontend && npm test`) covering the pure session helpers with fake timers.

> [!note] Implemented vs. planned
> **UT-001–UT-011** (health/login) and **UT-033–UT-041** (signup) are implemented and passing as of build `c568b28` — 32 pytest cases (the validation rows are parametrized), executed 10/29/26. **UT-042–UT-047** (data-endpoint authentication, the inventory read, and CORS) are implemented and passing as of build `61f872e` — 45 pytest cases, executed 11/22/26. **Update 12/01/26:** the Supabase→local-Postgres migration rewrote the suite against the new DB seam — **55 pytest cases** now pass offline. Message changes ripple through older rows: 503 is now "Database is unavailable" (UT-010/UT-040/UT-045), the 403 unconfirmed-email case is removed (UT-033 — no email confirmation exists locally), signup no longer has an auto-sign-in fallback (UT-037 — the session is issued in the same transaction), and the session payload drops `refresh_token`. Logout and idle-timeout coverage (UT-012/UT-013/UT-015 territory) is now implemented and passing (`test_logout.py`, `test_idle_timeout.py` — controllable-clock tests), plus frontend vitest coverage for `isExpired`/`isIdle`. **Update 12/01/26 (B1):** **UT-016–UT-023** (role checks and the invitation lifecycle) are now implemented and passing (`test_rbac.py`, `test_invitations.py`) — **71 pytest cases** pass offline. Signup is retired per DEC-003, so `test_signup.py` was rewritten as a 410-retirement test (UT-034–UT-041 are superseded — no account is ever created through that route). **UT-026–UT-032** (customers, orders) were planned for endpoints not built yet — added by Patricia Alfonso in commit `0cf6f9c`, 10/28/26. **Update 12/02/26 (C1):** `test_c1_schema.py` adds the schema-migration check — it applies the baseline migration, the C1 forward migration and the C1 rollback against a real Postgres and runs the SQL assertions in `backend/db/verify/`. It is the one module that is **not** offline: it is skipped unless `TEST_DATABASE_URL` points at a throwaway database, so the default run at that point was **71 passed / 1 skipped**. The same checks are documented as IT-007–IT-012 in §8.e, because they exercise the real schema rather than the mocked seam. **Update 12/02/26 (C2):** **UT-024–UT-029** (customer create/validation/hyphenated names/status/search/404) and **UT-048–UT-052** (member write gate, delete/404/409, database-unavailable 503, glob translation) are now implemented and passing (`test_customers.py`, `test_customers_search.py`); the wildcard syntax is decided in DEC-020 (`*`/`?` glob → ILIKE). The default suite is **105 passed / 1 skipped**, and the customer pages now read/write the live API instead of mock data. **UT-030–UT-032** (orders) were planned for C3 (now implemented, below). **Update 12/02/26 (C4):** **UT-053–UT-071** (shipments, the shipping catalogue, the shipment options, the reports and GEN-030) are now implemented and passing (`test_shipments.py`, `test_shipping_catalog.py`, `test_reports_shipments.py`); the default suite is **218 passed / 2 skipped** — the two skipped modules are the schema checks that need a real Postgres (`test_c1_schema.py` and `test_c4_schema.py`), each skipped unless `TEST_DATABASE_URL` names a throwaway database. ORD-014 (post-shipment modify/cancel billing) and the partial-shipment reservation consumption were **planned for C3** (completed below). **Update 12/02/26 (C3):** the order API is implemented — `POST /api/orders` (server-side totals, atomic reservation, ORD-012 limits, GEN-028 customer gate), `GET /api/orders` and `/api/orders/<id>`, `PATCH`, `cancel`, `payments`, `availability` and `shortage-ticket`; `POST /api/shipments` now consumes reservations for exactly the shipped quantity, and post-shipment modify/cancel bills the incurred shipping (ORD-014). **UT-030–UT-032** and **UT-072–UT-083** are covered by `test_orders.py` and the two shipment-reservation cases in `test_shipments.py` (limits, shortage ETA, cancellation restoration, ORD-014/ORD-015, RBAC, 503, and the pre-C3 unreserved-shipment regression). **UT-084–UT-092** cover the pure helpers in `order_logic.py` (`test_order_logic.py`: line fulfillment, reservation deltas, incurred shipping, ORD-014 billing, payment-date sync, retention and the orders response builder). The default suite is **291 passed / 4 skipped**; the four skips are the real-Postgres schema and concurrency checks. **Final execution 12/03/26 (C5/C6 + final delivery):** `python -m pytest tests/ -q` reports **455 passed, 7 skipped** (2.27 s); the seven skips are the real-Postgres schema/concurrency modules, each run separately in §8.g/§10.d. The frontend `npm test` suite reports **39 passed** across 8 files.

| Test ID | Unit/component | Objective | Setup / data | Procedure | Expected result | Requirement(s) |
|---|---|---|---|---|---|---|
| UT-001 | `GET /api/health` | Health check responds | Flask test client | `GET /api/health` | 200, `{"status":"ok"}` | REQ-011 |
| UT-002 | `POST /api/login` input validation | Reject missing credentials | JSON body with one or both of `email`/`password` absent (empty object, missing email only, missing password only) | `POST /api/login` for each case | 400, `{"error":"Email and password are required"}` | REQ-011 |
| UT-003 | `POST /api/login` input validation | Reject blank credentials | Empty email, empty password, whitespace-only email | `POST /api/login` for each case | 400, same error message | REQ-011 |
| UT-004 | `POST /api/login` input validation | Reject null credentials | `email: null` and `password: null` in body | `POST /api/login` for each case | 400, same error message (no 500 crash) | REQ-011 |
| UT-005 | `POST /api/login` input validation | Reject non-object request bodies | Non-JSON form-encoded body; JSON array; JSON string | `POST /api/login` with each body type | 400 with JSON error, no 500 | REQ-011 |
| UT-006 | `POST /api/login` input validation | Normalize email whitespace | `"  user@example.com  "` with a mocked auth client | `POST /api/login`, inspect credentials passed to auth | 200; auth client receives stripped email `user@example.com` | REQ-011 |
| UT-007 | `POST /api/login` success path | Valid credentials log in | Mocked Supabase returning a user (`id`, `email`) | `POST /api/login` with valid email/password | 200, `{"message":"Login successful","user":{...}}` | REQ-002 |
| UT-008 | `POST /api/login` failure path | Wrong password rejected | Mocked auth raising `AuthApiError` (invalid credentials) | `POST /api/login` with wrong password | 401, `{"error":"Invalid email or password"}` | REQ-002 |
| UT-009 | `POST /api/login` failure path | No-user response rejected | Mocked auth returning `user=None` | `POST /api/login` | 401, same invalid-credentials error | REQ-002 |
| UT-010 | `POST /api/login` failure path | Supabase not configured | Client factory patched to return `None` (missing `.env`) | `POST /api/login` with valid payload | 503, `{"error":"Supabase is not configured"}` | REQ-011 |
| UT-011 | `POST /api/login` failure path | Unexpected service failure handled | Mocked auth raising an unexpected `RuntimeError` | `POST /api/login` | 502, `{"error":"Authentication service is unavailable"}` (no stack trace leaked) | REQ-011 |
| UT-012 | `POST /api/logout` | Logout ends the session | Mocked Supabase `sign_out`; valid session token | `POST /api/logout` | 200, `{"message":"Logged out"}`; `sign_out` called once | REQ-002 |
| UT-013 | `POST /api/logout` | Logout without a session is handled | No session token | `POST /api/logout` | 401 with JSON error, no 500 | REQ-002, REQ-011 |
| UT-014 | Auth guard (protected routes) | Reject unauthenticated requests | No token or invalid token | `GET /api/customers` | 401, `{"error":"Authentication required"}` | REQ-002, REQ-003 |
| UT-015 | Session timeout | Expired session is rejected | Token with expired timestamp (mocked clock) | `GET /api/customers` with expired token | 401, session-expired message | REQ-002, REQ-011 |
| UT-016 | Role check helper | Admin allowed on admin-only route | Mocked user with role `admin` | `GET /api/admin/users` | 200 | REQ-003, REQ-010 |
| UT-017 | Role check helper | Member blocked from admin-only route | Mocked user with role `member` | `GET /api/admin/users` | 403, `{"error":"Forbidden"}` | REQ-003, REQ-010 |
| UT-018 | Role check helper | Missing or unknown role denied | Mocked user with no role / role `"guest"` | `GET /api/admin/users` | 403 (deny by default) | REQ-003, REQ-011 |
| UT-019 | `POST /api/invitations` | Admin creates an invitation | Mocked admin; body `{"email":"new@example.com","role":"member"}` | `POST /api/invitations` | 201, invitation record returned | REQ-001, REQ-010 |
| UT-020 | `POST /api/invitations` | Member cannot create invitations | Mocked member user | `POST /api/invitations` | 403 | REQ-001, REQ-003 |
| UT-021 | `POST /api/invitations` | Reject invalid invitation email | Body with `"not-an-email"` and with missing email | `POST /api/invitations` for each case | 400 with reason and minimum requirement | REQ-001, REQ-011 |
| UT-022 | `POST /api/accept-invite` | Valid invitation creates account | Mocked valid, unused invitation token; strong password | `POST /api/accept-invite` | 201, account created, invitation marked used | REQ-001 |
| UT-023 | `POST /api/accept-invite` | Invalid, expired, or reused token rejected | Unknown token; expired token; already-used token | `POST /api/accept-invite` for each case | 400/410 with clear error; no account created | REQ-001, REQ-011 |
| UT-024 | `POST /api/customers` | Create customer with valid data | Mocked insert; name, shipping address, billing address, status `preferred` | `POST /api/customers` | 201, customer returned with an id and nested shipping/billing addresses; both `customer_addresses` rows written with kinds shipping/billing | REQ-005 |
| UT-025 | `POST /api/customers` | Reject missing required fields | Body missing name; body missing shipping address line 1 | `POST /api/customers` for each case | 400, "Name is required" / "Shipping address line 1 is required"; nothing written | REQ-005, REQ-011 |
| UT-026 | `POST /api/customers` | Accept hyphenated names | Customer name `"Mary-Jane Smith-Lee"` (single free-text `name` field, not first/last) | `POST /api/customers` | 201, name stored unchanged and not split or character-restricted | REQ-005 |
| UT-027 | `POST /api/customers` | Reject invalid customer status | Status `"vip"` (not preferred/ok/shaky) | `POST /api/customers` | 400, lists allowed values; nothing written | REQ-005, REQ-011 |
| UT-028 | `GET /api/customers?search=` | Wildcard name search | Mocked customers "Smith-Lee", "Smyth", "Jones"; DEC-020 glob search `Sm*` | `GET /api/customers?search=Sm*` | 200; bound ILIKE pattern `%Sm%` across name/email/phone; returns Smith-Lee and Smyth only | REQ-005 |
| UT-029 | `GET /api/customers/<id>` | Unknown customer id handled | Mocked empty result; also a non-UUID id | `GET /api/customers/999` | 404 with JSON error ("Customer not found") | REQ-005, REQ-011 |
| UT-048 | `POST`/`PUT`/`DELETE /api/customers` | Members cannot mutate customers | Mocked member profile; valid create/update payload | Each write route | 403 "You do not have permission to perform this action"; no transaction executed | REQ-003, REQ-005 |
| UT-049 | `DELETE /api/customers/<id>` | Delete succeeds / unknown id handled | Mocked delete returning a row; then an empty result | `DELETE /api/customers/<id>` for each | 204 on success; 404 for an unknown id | REQ-005 |
| UT-050 | `DELETE /api/customers/<id>` | Customer referenced by an order cannot be deleted | Mocked foreign-key violation (`orders.customer_id` on delete restrict) | `DELETE /api/customers/<id>` | 409, "Customer has orders and cannot be deleted" | REQ-005, REQ-011 |
| UT-051 | `GET`/`POST /api/customers` | Database unavailable is reported honestly | Query seam raising `psycopg.OperationalError` | Any customer request | 503, `{"error":"Database is unavailable"}` | REQ-011 |
| UT-052 | `_build_search_pattern` | Glob translation unit cases | Terms `Sm*`, `O*-Bri`, `S?ith`, `100% Co`, `under_score`, `a\b`, blank | Call the helper directly | `%Sm%`, `%O%-Bri%`, `%S_ith%`, `%100\% Co%`, `%under\_score%`, `%a\\b%`, `None` (case-insensitive contains; literal `%`/`_`/`\` escaped) | REQ-005 |
| UT-030 | `POST /api/orders` | Order total calculation | Two line items (cost 100.00 and 50.00); shipping is incurred at shipment (DEC-023) | `POST /api/orders` | 201, subtotal = 150.00, total = 150.00; a client-supplied total/price is ignored | REQ-006 |
| UT-031 | `POST /api/orders` | Order requires an existing customer | Body with nonexistent `customer_id` | `POST /api/orders` | 400/404, order not created | REQ-006, REQ-011 |
| UT-032 | `POST /api/orders` | Reject empty or invalid line items | No line items; quantity 0; negative quantity | `POST /api/orders` for each case | 400 with reason | REQ-006, REQ-011 |
| UT-033 | `POST /api/login` failure path | Unconfirmed email reported distinctly | Mocked auth raising `AuthApiError` (code `email_not_confirmed`) | `POST /api/login` | 403, `{"error":"Confirm your email before signing in"}` — not masked as invalid credentials | REQ-002, REQ-011 |
| UT-034 | `POST /api/signup` input validation | Reject missing/blank name or email and short/missing password | Payloads with absent name, blank name, absent/empty email, password < 8 chars, no password | `POST /api/signup` for each case | 400 with the specific message (e.g. `"Full name is required"`, `"Password must be at least 8 characters"`) | REQ-001, REQ-011 |
| UT-035 | `POST /api/signup` input validation | Reject non-object request body | JSON array body | `POST /api/signup` | 400 with JSON error, no 500 | REQ-001, REQ-011 |
| UT-036 | `POST /api/signup` success path | Creates a pre-confirmed user and returns a session | Mocked `admin.create_user` + `sign_in_with_password` returning a session | `POST /api/signup` with valid payload | 201; `email_confirm` is `True`; `user_metadata.full_name` set; `session` block returned | REQ-001 |
| UT-037 | `POST /api/signup` success path | Account creation survives auto sign-in failure | `create_user` succeeds; sign-in raises `AuthApiError` | `POST /api/signup` | 201 with `session: null` and a message telling the user to sign in | REQ-001, REQ-011 |
| UT-038 | `POST /api/signup` failure path | Duplicate email rejected | Mocked `create_user` raising code `email_exists` | `POST /api/signup` | 409, `{"error":"An account with that email already exists"}` | REQ-001, REQ-011 |
| UT-039 | `POST /api/signup` failure path | Weak password rejected | Mocked `create_user` raising `AuthWeakPasswordError` | `POST /api/signup` | 400 with the reason | REQ-001, REQ-011 |
| UT-040 | `POST /api/signup` failure path | Supabase not configured | Client factory patched to return `None` (missing `.env`) | `POST /api/signup` with valid payload | 503, `{"error":"Supabase is not configured"}` | REQ-011 |
| UT-041 | `POST /api/signup` failure path | Unexpected service failure handled | Mocked `create_user` raising an unexpected `RuntimeError` | `POST /api/signup` | 502, `{"error":"Account creation is unavailable"}` (no stack trace leaked) | REQ-011 |
| UT-042 | `GET /api/inventory` authentication | Reject unauthenticated requests | Missing `Authorization` header; empty header; token without scheme; wrong scheme (`Basic`); empty token; whitespace-only token | `GET /api/inventory` for each case | 401, `{"error":"Authentication required"}` | REQ-002, REQ-003, REQ-011 |
| UT-043 | `GET /api/inventory` authentication | Reject invalid or expired token | Mocked auth raising `AuthApiError` for the presented token | `GET /api/inventory` with `Authorization: Bearer not-a-real-token` | 401, `{"error":"Invalid or expired token"}` | REQ-002, REQ-011 |
| UT-044 | `GET /api/inventory` success path | Valid token returns inventory from the real schema table | Mocked `auth.get_user` returning a user; mocked table query returning one row | `GET /api/inventory` with a valid bearer token | 200 with the row; the query targets `inventory_items` (not `Inventory`) | REQ-007 |
| UT-045 | `GET /api/inventory` failure path | Supabase not configured | Client factory patched to return `None` (missing `.env`) | `GET /api/inventory` with any bearer token | 503, `{"error":"Supabase is not configured"}` | REQ-011 |
| UT-046 | Public endpoints | Auth endpoints stay public | No `Authorization` header | `GET /api/health`; `POST /api/login` (empty body); `POST /api/signup` (empty body) | 200 for health; 400 validation errors for login/signup — no 401 | REQ-002, REQ-011 |
| UT-047 | CORS allowlist | Browser origins outside the allowlist are rejected | Default `CORS_ORIGINS` (Vite dev origin) | `GET /api/health` with an allowed origin and with an unlisted origin | Allowed origin echoed in `Access-Control-Allow-Origin`; unlisted origin gets no header | REQ-011 |
| UT-084 | `derive_line_fulfillment` | Fulfillment is derived, never stored | Lines of 5 units: none shipped, 2 shipped, 3+2 shipped across two boxes | Call the function | `unshipped` / `partial` / `full`; quantities sum across boxes; remaining is clamped at 0 | REQ-006, REQ-008 |
| UT-085 | `sync_reservations_on_box_change` | Box changes move committed stock by the exact delta | Ordered 5, committed 5; ship 2; then reduce a box 3 → 1 (committed 2); then an unchanged box | Call the function for each case | Committed 5 → 3 (delta +2); 2 → 4 (delta −2); unchanged → no-op, empty delta map | REQ-007, REQ-008 |
| UT-086 | `sync_reservations_on_box_change` | Invalid shipments are rejected | Ship 6 of 5; unknown order item; ship 3 with committed 1 | Call the function for each case | `INVALID_SHIPPED_QUANTITY` 422; `INVALID_ORDER_ITEM` 422; `INSUFFICIENT_COMMITTED_STOCK` 409 with committed stock untouched | REQ-007, REQ-008 |
| UT-087 | `sum_incurred_shipping` | Shipping is summed from rate-derived costs | Shipment cost 40.00 plus a shipment with only box costs 5.10 + 4.90; empty list; 1.005 | Call the function | 50.00; 0.00; 1.01 (half-up rounding) | REQ-008 |
| UT-088 | `apply_ord_014_post_shipment_billing` | Post-shipment cancel/modify bills incurred shipping | Shipped order, shipment cost 40.00, billed 0 → cancel (client payload says total 0.01); partially shipped, subtotal 200, billed 15 → modify; billed 50, incurred 40 → modify | Call with each action | Cancel: status `cancelled`, billed 40.00, total 40.00; modify: total 240.00, adjustment +25.00; over-billed: adjustment −10.00 (refund); client payload ignored | ORD-014 |
| UT-089 | `apply_ord_014_post_shipment_billing` | Pre-shipment cancel zeroes charges; bad action rejected | Reserved order, no shipments → cancel; shipped order with action `refund` | Call the function | Status `cancelled`, total/shipping 0.00; `INVALID_ACTION` 400 | ORD-014 |
| UT-090 | `sync_payment_date_to_shipments` | Payment date reaches every shipment | Date string `2026-12-02`; naive datetime; aware ISO string | Call with two shipments each | Order `payment_date` is `2026-12-02`; each shipment gets `2026-12-02T00:00:00+00:00`; naive datetimes are treated as UTC; aware strings preserved | ORD-015, SHP-011 |
| UT-091 | `teardown_order_respecting_retention` | The retention guard is honored | Delete succeeds; error with `pgcode` `ICE01`; error whose message contains `ICE01`; unrelated `RuntimeError` | Call with each delete function | Success dict; `SHIPMENT_RETENTION_HOLD` 409 (both ICE01 forms); other error re-raised unchanged | SHP-011 |
| UT-092 | `build_orders_response_for_shipments` | `GET /api/orders` shape stays compatible with the shipment form | Order with lines, customer, one shipment at 40.00 (and one order with no shipments, stored shipping 7.50) | Call the function | Shipping 40.00, total 240.00, customer/items/destinations shaped as the form expects; no shipments → stored cost 7.50, total 107.50, default status `reserved` | GEN-030, REQ-008 |


### 8.c. Unit Test Review Notes *(Optional)*

- Reviewed 12/03/26: 455 backend cases (49 modules) and 39 frontend vitest cases; all pass, 7 skipped. The suite is genuinely offline — `conftest.py`'s `fake_db` SQL-keyword router and `fixed_session` mean no `.env` or database is needed, which is why it runs in ~2 s on every change.
- **Strengths:** the order logic (469 cases), shipment routes (947 lines of tests), customer CRUD/RBAC and the ticket lifecycle are covered against real business rules, not just status codes. The concurrency test (`test_c3_concurrency.py`) proves exactly one of two simultaneous reservations wins — the kind of test that catches a real oversell bug.
- **Coverage gaps found:** shipment fixtures pre-populate `shipped_at`/`delivered_at`, so the suite never catches that the API does not write them (R-014). There are no tests for inventory item creation/retirement or planned-receipt conversion because those endpoints do not exist (R-012). The frontend suite covers pure helpers (`session`, `chart`, `help-content`, value lists) but not page-level rendering or form behavior.
- **Action:** extend `test_shipments.py` to assert timestamps after a status transition, and add route tests alongside the inventory write surface when it lands. Pair every new endpoint with test rows in the same PR (the R-007 mitigation that worked).

### 8.d. Unit Test / Retest Results

Executed 10/29/26 against build `c568b28` with `python -m pytest tests/ -v`: **32 passed** (0.16s). Rows UT-012–UT-032 are not executed — those endpoints are not implemented yet. Re-executed 11/22/26 against build `61f872e`: **45 passed** (0 failed) — the original 32 still pass, plus the new UT-042–UT-047 authentication/CORS cases. Re-executed 12/01/26 after the local-Postgres migration: **55 passed** — the suite was rewritten against the `db` seam (older result rows below reflect the Supabase-era messages and are superseded where noted in §8.b). Re-executed 12/01/26 after B1 (RBAC + invitation flow): **71 passed** (0 failed, ~2s, fully offline) — UT-016–UT-023 now covered by `test_rbac.py` and `test_invitations.py`, plus the signup 410-retirement test and updated login/inventory/logout/idle fixtures for the per-request profile check. Re-executed 12/02/26 after C1 (schema expansion): **71 passed, 1 skipped** (0 failed, ~2s, still fully offline) — no existing case changed, because the migration does not alter any column the current routes read; the one skipped module is `test_c1_schema.py`, which needs a real Postgres and is documented as IT-007–IT-012 in §8.e/§8.g. Run separately with `TEST_DATABASE_URL` set, that module reports **1 passed**. Re-executed 12/02/26 after C4 (shipments): **218 passed, 2 skipped** (0 failed, ~2s, fully offline) — UT-053–UT-071 are now covered by `test_shipments.py`, `test_shipping_catalog.py` and `test_reports_shipments.py`; the second skipped module is the C4 schema check, which needs a real Postgres. The C4 schema was also verified end-to-end against a scratch database by `backend/db/verify/verify_c4_schema.sh`: the migration applies on top of the baseline and C1, the assertions pass, the rollback restores the C1 shape, and the migration re-applies cleanly. The module was exercised against the live database as well — creating a shipment with a box, watching the activity history grow, recording a loss/damage and seeing the linked ticket, the retention trigger refusing a delete inside the window and allowing it after, GEN-030 refusing a shipping-address change, and a member's role limits holding. Re-executed 12/02/26 after C3 (orders): **291 passed, 4 skipped** (0 failed, ~2s offline) — UT-030–UT-032 and the C3 rules are covered by `test_orders.py`, and UT-082/UT-083 (reserved and unreserved shipment consumption) by `test_shipments.py`; the four skipped tests are the real-Postgres checks (`test_c1_schema.py`, `test_c4_schema.py`, and the two cases in `test_c3_concurrency.py`). A live regression check against the demo order confirmed the "Unable to create shipment" defect is fixed: an order with no C3 reservation now ships, on-hand drops by the shipped quantity and a `shipment` ledger row is written; a C3 order's partial shipment still consumes exactly the shipped reservation (committed 3 → 1) and drops on-hand by 2. The C3 schema was verified end-to-end by `backend/db/verify/verify_c3_schema.sh` (migration, assertions, rollback to the C4 shape, re-apply), and `test_c3_concurrency.py` was run with `TEST_DATABASE_URL`: two simultaneous 7-unit reservations against 10 available — exactly one succeeds, leaving 7 committed and 3 available.

Re-executed 12/02/26 after C2 (customers): **105 passed, 1 skipped** (0 failed, ~2s, still fully offline) — UT-024–UT-029 are now covered by `test_customers.py` and `test_customers_search.py`, with the extra coverage recorded as UT-048–UT-052 (member write gate, delete/404, delete-with-orders 409, database-unreachable 503, glob translation). The same routes were exercised against the live Postgres in Docker (create a hyphenated customer with distinct addresses → search `Sm*` and `O*-Bri` → validation 400s → detail 404 → update upsert → delete 204 → subsequent 404).

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| UT-001 | c568b28 | 10/29/26 | Aaron | 200, `{"status":"ok"}` — as expected | Pass | — | — |
| UT-002 | c568b28 | 10/29/26 | Aaron | 400 for all missing-credential cases — as expected | Pass | — | — |
| UT-003 | c568b28 | 10/29/26 | Aaron | 400 for all blank-credential cases — as expected | Pass | — | — |
| UT-004 | c568b28 | 10/29/26 | Aaron | 400 for null credentials, no 500 — as expected | Pass | — | — |
| UT-005 | c568b28 | 10/29/26 | Aaron | 400 for non-JSON and non-object bodies, no 500 — as expected | Pass | — | — |
| UT-006 | c568b28 | 10/29/26 | Aaron | 200; auth client received stripped email — as expected | Pass | — | — |
| UT-007 | c568b28 | 10/29/26 | Aaron | 200 with user and full session block — as expected | Pass | — | — |
| UT-008 | c568b28 | 10/29/26 | Aaron | 401, `{"error":"Invalid email or password"}` — as expected | Pass | — | — |
| UT-009 | c568b28 | 10/29/26 | Aaron | 401, invalid-credentials error — as expected | Pass | — | — |
| UT-010 | c568b28 | 10/29/26 | Aaron | 503, `{"error":"Supabase is not configured"}` — as expected | Pass | — | — |
| UT-011 | c568b28 | 10/29/26 | Aaron | 502, no stack trace leaked — as expected | Pass | — | — |
| UT-033 | c568b28 | 10/29/26 | Aaron | 403, unconfirmed-email message — as expected | Pass | — | — |
| UT-034 | c568b28 | 10/29/26 | Aaron | 400 with specific messages for all 6 invalid payloads — as expected | Pass | — | — |
| UT-035 | c568b28 | 10/29/26 | Aaron | 400 for JSON array body, no 500 — as expected | Pass | — | — |
| UT-036 | c568b28 | 10/29/26 | Aaron | 201; `email_confirm: True`, `full_name` in metadata, session returned — as expected | Pass | — | — |
| UT-037 | c568b28 | 10/29/26 | Aaron | 201 with `session: null` and sign-in fallback message — as expected | Pass | — | — |
| UT-038 | c568b28 | 10/29/26 | Aaron | 409, duplicate-email message — as expected | Pass | — | — |
| UT-039 | c568b28 | 10/29/26 | Aaron | 400, weak-password reason — as expected | Pass | — | — |
| UT-040 | c568b28 | 10/29/26 | Aaron | 503, not-configured message — as expected | Pass | — | — |
| UT-041 | c568b28 | 10/29/26 | Aaron | 502, `{"error":"Account creation is unavailable"}` — as expected | Pass | — | — |
| UT-042 | 61f872e | 11/22/26 | Aaron | 401 for all missing/malformed-header cases — as expected | Pass | — | — |
| UT-043 | 61f872e | 11/22/26 | Aaron | 401, `{"error":"Invalid or expired token"}` — as expected | Pass | — | — |
| UT-044 | 61f872e | 11/22/26 | Aaron | 200 with the row; query targeted `inventory_items` — as expected | Pass | — | — |
| UT-045 | 61f872e | 11/22/26 | Aaron | 503, `{"error":"Supabase is not configured"}` — as expected | Pass | — | — |
| UT-046 | 61f872e | 11/22/26 | Aaron | Health 200; login/signup 400 validation, no 401 — as expected | Pass | — | — |
| UT-047 | 61f872e | 11/22/26 | Aaron | Allowed origin echoed; unlisted origin gets no `Access-Control-Allow-Origin` — as expected | Pass | — | — |
| UT-016 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Admin passes the `require_role` check (request reaches view validation, 400) — as expected | Pass | — | — |
| UT-017 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Member → `POST /api/invitations` → 403 "You do not have permission to perform this action"; nothing written — as expected | Pass | — | — |
| UT-018 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Missing profile row → 403 "Account is not configured"; unknown role string → 403 (deny-by-default) — as expected | Pass | — | — |
| UT-019 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Admin creates invitation → 201; stored token param is the SHA-256 hash ≠ raw token in `invite_url`; expiry ≈ +7 days; `org_id` forced to the caller's org — as expected | Pass | — | — |
| UT-020 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Member and unauthenticated create → 403/401 respectively — as expected | Pass | — | — |
| UT-021 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Blank email → 400; role outside member/admin → 400; duplicate pending invite → 409 — as expected | Pass | — | — |
| UT-022 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Valid token accept → 201; profile inserted with the invited role + org; invitation marked used in the same transaction — as expected | Pass | — | — |
| UT-023 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron | Unknown token → 404; used → 410; expired → 410; short password → 400; duplicate email → 409; no account created in any failure case — as expected | Pass | — | — |
| UT-024 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | `POST /api/customers` with name, shipping, billing, status `preferred` → 201; both address rows written (kinds shipping/billing); the returned customer carries an id and both nested addresses — as expected | Pass | — | — |
| UT-025 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Missing name → 400 "Name is required"; missing shipping line 1 → 400 "Shipping address line 1 is required"; nothing written — as expected | Pass | — | — |
| UT-026 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | "Mary-Jane Smith-Lee" → 201 and stored unchanged in the insert parameters — as expected | Pass | — | — |
| UT-027 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Status `vip` → 400 listing preferred/ok/shaky; nothing written — as expected | Pass | — | — |
| UT-028 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | `GET /api/customers?search=Sm*` builds the bound pattern `%Sm%` across name/email/phone; returns Smith-Lee/Smyth, not Jones (and the live run returned Smith-Lee) — as expected | Pass | — | — |
| UT-029 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Unknown customer id → 404 "Customer not found"; a non-UUID id is also mapped to 404 — as expected | Pass | — | — |
| UT-048 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Member POST/PUT/DELETE → 403 "You do not have permission to perform this action" and `transaction_executes == []`; member GET → 200 — as expected | Pass | — | — |
| UT-049 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Delete → 204 with the SQL scoped to `(id, org)`; unknown id → 404 — as expected | Pass | — | — |
| UT-050 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | `ForeignKeyViolation` on delete → 409 "Customer has orders and cannot be deleted" — as expected | Pass | — | — |
| UT-051 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | `OperationalError` → 503 "Database is unavailable" — as expected | Pass | — | — |
| UT-052 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron | Glob translation: `Sm*`→`%Sm%`, `O*-Bri`→`%O%-Bri%`, `S?ith`→`%S_ith%`, `100% Co`→`%100\% Co%`, `under_score`→`%under\_score%`, `a\b`→`%a\\b%`, blank→`None` — as expected | Pass | — | — |

| Test ID | Component | Objective | Test data | Procedure | Expected result | Requirement(s) |
|---|---|---|---|---|---|---|
| UT-053 | `GET /api/shipments` | Shipments are queried by customer, city, status and dates | Mocked shipments; `?customer=Har*`, `?city=Seattle`, `?status=in_transit`, `?shipped_from=`, `?shipped_to=`, `?expected_from=`, `?expected_to=` | `GET /api/shipments` with each filter | 200; the DEC-020 glob reaches the customer name as a bound `ILIKE` parameter, and each filter appears in the generated SQL with a bound value (SHP-007) | REQ-008 |
| UT-054 | `POST /api/shipments` | A shipment is created with boxes and a per-box method | An order with lines; a method and a vendor of the same shipping type; an active rate for the destination region | `POST /api/shipments` | 201; the shipment, its boxes and its box items are written in one transaction, and the first activity-history row is appended (SHP-002/003) | REQ-008 |
| UT-055 | `POST /api/shipments` | A method or vendor invalid for the destination region is refused | A method and a vendor whose shipping types disagree; a method and vendor in the wrong region; no maintained rate for the region | `POST /api/shipments` for each case | 400 with a message naming the problem; nothing written (SHP-004/005) | REQ-008 |
| UT-056 | `GET /api/shipping/options` | Shipping options come from the maintained lists, with rates and vendor ratings | Mocked rates whose vendor type matches the method type, in the destination region, effective today | `GET /api/shipping/options?region_id=` | 200; the option carries the method, the vendor, its rating and the rate; the query excludes a type mismatch and a future `effective_from` (SHP-006) | REQ-008 |
| UT-057 | `POST /api/shipments` | The shipping cost comes from the rate, not from the client | A rate of 42.50; a payload that also sends `shipping_cost: 9999.99` | `POST /api/shipments` | 201; 42.50 reaches the insert and 9999.99 does not (DEC-021) | REQ-011, REQ-008 |
| UT-058 | `PUT /api/shipments/<id>` | Status transitions and the member's acknowledge-only role | A shipment in each status; a member setting `delivered`/`delayed` and an internal status | `PUT /api/shipments/<id>` for each case | An allowed transition is 200; an invalid one is 400 naming the allowed next statuses; a member setting an internal status is 403 (DEC-022) | REQ-003, REQ-008 |
| UT-059 | `POST /api/shipments/<id>/events` | Activity history is appended on every change | A shipment and a status change; a member posting a note | `PUT /api/shipments/<id>` and `POST /api/shipments/<id>/events` | The status change writes a shipment event; a member's note is accepted while a member's status event is 403 (NB-004) | REQ-008 |
| UT-060 | `POST /api/shipments/<id>/loss-damage` | A lost or damaged box stores the problem, the vendor and the cost | A shipment, a vendor and a box | `POST /api/shipments/<id>/loss-damage` | 201; the record carries the problem type, the description, the vendor and the cost (SHP-008) | REQ-008 |
| UT-061 | `POST /api/shipments/<id>/loss-damage` | A loss/damage record raises a linked trouble ticket | The same shipment and vendor | `POST /api/shipments/<id>/loss-damage` | 201; `shipment_loss_damage` and `trouble_tickets` are both written in one transaction and the ticket id is written back onto the record (SHP-009) | REQ-009 |
| UT-062 | `POST /api/shipments` | A reshipment is traceable to the original | A payload naming `reshipment_of_shipment_id` for a shipment of the same order | `POST /api/shipments` | 201; the insert records `reshipment_of_shipment_id`, and a reference to a shipment of another order is 400 (SHP-010) | REQ-008 |
| UT-063 | Retention | A shipment is retained until 30 days past the later of delivery and payment | A shipment with no milestone; one delivered but unpaid; one inside the window; one past it | A direct `DELETE` in each case | Every delete inside the window raises with SQLSTATE `ICE01`; a delete past the later milestone succeeds (SHP-011) | REQ-008 |
| UT-064 | The three shipment reports | The shipment-status reports return the right rows | Mocked ready-to-ship orders, undelivered shipments and loss/damage records | `GET /api/reports/shipments/{ready-to-ship,shipped-not-delivered,lost-damaged}` | 200 for each; the ready-to-ship report covers `ready_to_ship` orders with no shipment, the shipped-not-delivered report covers undelivered `shipped`/`in_transit`/`delayed` shipments, and the lost/damaged report groups by problem type with a total cost (SHP-012/013/014) | REQ-008 |
| UT-065 | The shipment reports | Report date validation | A malformed date; a `from` later than `to` | `GET /api/reports/shipments/lost-damaged` for each case | 400 with a message; no report built | REQ-011 |
| UT-066 | `PUT /api/customers/<id>` | A shipping-address change is refused after a shipment | A customer with a shipment and a changed shipping address | `PUT /api/customers/<id>` | 409, "The shipping address cannot be changed after a shipment has been created"; nothing written (GEN-030) | REQ-005, REQ-008 |
| UT-067 | `PUT /api/customers/<id>` | The address freeze does not block other edits | A customer with no shipment and a changed shipping address; a customer with a shipment and a changed billing address, name or status | `PUT /api/customers/<id>` for each case | 200 in every case | REQ-005, REQ-008 |
| UT-068 | `PUT /api/customers/<id>` | The shipping region round-trips | A region sent on create; a region omitted on update | `POST /api/customers` then `PUT /api/customers/<id>` | The region is persisted and returned; an update that omits it leaves the stored region unchanged | REQ-005, REQ-008 |
| UT-069 | `GET /api/shipping/<collection>` | The catalogue matrix | Both roles reading; a member writing | `GET` and `POST` on each collection | Both roles read; a member's write is 403 and nothing is written | REQ-003, REQ-008 |
| UT-070 | `GET /api/shipments` | The database-unreachable path | The query seam raising `psycopg.OperationalError` | Any shipment request | 503, `{"error":"Database is unavailable"}` | REQ-011 |
| UT-071 | `GET /api/orders` | The order list was a read-only enabler; C3 widened it | Mocked orders with their lines | `GET /api/orders` | 200; own-org orders with their lines; C3 adds create/update/reservation/totals (DEC-023) | REQ-006, REQ-008 |
| UT-072 | `POST /api/orders` | Server-side totals ignore a tampered client price/total | Two lines priced by inventory; a payload that also sends `unit_price`, `subtotal_amount`, `shipping_cost`, `total_amount` | `POST /api/orders` | 201; subtotal/total computed from the inventory prices; the client values never reach the row (ORD-006) | REQ-006 |
| UT-073 | `POST /api/orders` | Order-size limits by customer status | OK at $3,000.00/$3,000.01; shaky at $500.00/$500.01; preferred above $3,000 | `POST /api/orders` for each case | 201/400; 201/400; 201 (ORD-012) | REQ-006 |
| UT-074 | `POST /api/orders` | An incomplete customer blocks the order | A nonexistent customer; a customer with no shipping address | `POST /api/orders` for each case | 404; 400 — nothing written (GEN-028) | REQ-006 |
| UT-075 | `POST /api/orders` | A shortage shows available quantity and expected replenishment | An item with insufficient available stock and a planned receipt | `POST /api/orders` | 409 `{"error":"Insufficient inventory","shortage":[{requested_quantity, available_quantity, expected_date}]}` (ORD-009) | REQ-006, REQ-007 |
| UT-076 | `POST /api/orders` | A successful order creates a reservation distinct from shipment consumption | Available stock | `POST /api/orders` then inspect the transaction | The conditional `quantity_committed` update runs and an `inventory_reservations` row is written (ORD-010) | REQ-006, REQ-007 |
| UT-077 | `POST /api/orders/<id>/cancel` | Cancelling an unfinished order releases the reservation | An order with an active reservation and no shipment | `POST /api/orders/<id>/cancel` | 200; the reservation is released and `quantity_committed` decremented; totals zero (GEN-031/032) | REQ-006 |
| UT-078 | `POST /api/orders/<id>/cancel` | Cancelling after shipment bills incurred shipping | A shipped order with `shipments.shipping_cost` | `POST /api/orders/<id>/cancel` | 200; status cancelled; `shipping_cost`/`total_amount` equal the incurred charge (ORD-014) | REQ-008 |
| UT-079 | `POST /api/orders/<id>/payments` | A payment date is recorded and mirrored to shipments | An order with a shipment | `POST /api/orders/<id>/payments` | 201; `order_payments` written; `orders.payment_received_at` and `shipments.payment_received_at` set (ORD-015) | REQ-006 |
| UT-080 | Order RBAC | Members create/read; modify/cancel/payment are admin-only | A member token | `PATCH`, `cancel`, `payments` as a member | 403 and no transaction executes; `POST`/`GET` succeed (DEC-002, DEC-023) | REQ-003, REQ-006 |
| UT-081 | `POST /api/orders/availability`, `POST /api/orders/shortage-ticket` | Stock check and the user-requested shortage ticket | A line above available; a customer | Both endpoints | availability → 200 with `sufficient=false` and `expected_date`; shortage-ticket → 201 trouble ticket (ORD-008/009/011) | REQ-006, REQ-009 |
| UT-082 | `POST /api/shipments` | Shipping a reserved order consumes exactly the shipped quantity | An order line with an active reservation; a box shipping part of it | `POST /api/shipments` | 201; `quantity_committed` drops by the shipped quantity, the unshipped balance stays reserved, and `inventory_reservations.consumed_quantity` advances (ORD-010) | REQ-006, REQ-008 |
| UT-083 | `POST /api/shipments` | A pre-C3 order with no reservation can still ship | An order line with no `inventory_reservations` row | `POST /api/shipments` | 201; the physical stock movement is written through `apply_inventory_movement` and on-hand drops by the shipped quantity (regression: "Unable to create shipment") | REQ-006, REQ-008 |

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| UT-084 | C3 #34 (PR #36) | 12/02/26 | Patricia | `derive_line_fulfillment`: unshipped / partial / full derived correctly; quantities sum across boxes; remaining clamped at 0 — as expected | Pass | — | — |
| UT-085 | C3 #34 (PR #36) | 12/02/26 | Patricia | `sync_reservations_on_box_change`: committed 5 → 3 (delta +2); 2 → 4 (delta −2); unchanged box → no-op — as expected | Pass | — | — |
| UT-086 | C3 #34 (PR #36) | 12/02/26 | Patricia | `sync_reservations_on_box_change` errors: 422 INVALID_SHIPPED_QUANTITY, 422 INVALID_ORDER_ITEM, 409 INSUFFICIENT_COMMITTED_STOCK; committed stock untouched — as expected | Pass | — | — |
| UT-087 | C3 #34 (PR #36) | 12/02/26 | Patricia | `sum_incurred_shipping`: 50.00 from shipment + box fallback; empty → 0.00; 1.005 → 1.01 — as expected | Pass | — | — |
| UT-088 | C3 #34 (PR #36) | 12/02/26 | Patricia | `apply_ord_014_post_shipment_billing`: cancel → billed 40.00, total 40.00; modify → total 240.00, adjustment +25.00; over-billed → −10.00; client payload ignored — as expected | Pass | — | — |
| UT-089 | C3 #34 (PR #36) | 12/02/26 | Patricia | `apply_ord_014_post_shipment_billing`: pre-shipment cancel → total/shipping 0.00; action `refund` → INVALID_ACTION 400 — as expected | Pass | — | — |
| UT-090 | C3 #34 (PR #36) | 12/02/26 | Patricia | `sync_payment_date_to_shipments`: shipments set to `2026-12-02T00:00:00+00:00`; naive datetime treated as UTC; aware string preserved — as expected | Pass | — | — |
| UT-091 | C3 #34 (PR #36) | 12/02/26 | Patricia | `teardown_order_respecting_retention`: `ICE01` via `pgcode` and via message → 409 SHIPMENT_RETENTION_HOLD; other errors re-raised — as expected | Pass | — | — |
| UT-092 | C3 #34 (PR #36) | 12/02/26 | Patricia | `build_orders_response_for_shipments`: shipping 40.00 / total 240.00 with shipments; stored 7.50 / 107.50 without; default status `reserved` — as expected | Pass | — | — |

### 8.e. Integration Test Plan

Unlike the unit tests in 8.b (DB seam mocked, single endpoint in isolation), integration tests exercise two or more real layers together. **Environment (updated 12/01/26):** the local stack — `docker compose up -d db` (local Postgres, schema auto-applies) with the backend's `.env` `DATABASE_URL` pointed at it; run the frontend (`npm run dev`) and backend (`python app.py`) for the UI tests. Tools: pytest + Flask test client for backend↔Postgres, Playwright for frontend↔backend. The database is local and disposable — reset with `docker compose down -v && docker compose up -d db`; use unique test emails per run. The IT rows below describing Supabase Auth/triggers describe the pre-migration design and are retained as history; their intent (signup → user+profile+session → login → UI session → route guard) carries over unchanged.

| Test ID | Integrated components | Objective | Setup / data | Procedure | Expected result | Requirement(s) |
|---|---|---|---|---|---|---|
| IT-001 | Flask backend ↔ Supabase Auth ↔ Postgres trigger | Account creation flows through all three layers into `profiles` | Test Supabase instance; backend `.env` configured; unused test email | `POST /api/signup` with full_name/email/password; then query `auth.users` and `profiles` | 201 with session block; auth.users row exists pre-confirmed; `profiles` row created by the `on_auth_user_created` trigger with the submitted `full_name` and `role='member'` | REQ-001, REQ-011 |
| IT-002 | Flask backend ↔ Supabase Auth | Credentials created by IT-001 authenticate and yield usable tokens | Account from IT-001 | `POST /api/login` with correct password; repeat with wrong password | 200 with `user` + full `session` (access/refresh/expires_at/token_type); wrong password → 401 `Invalid email or password` | REQ-002 |
| IT-003 | React login page ↔ Flask API ↔ Supabase | Complete login flow persists the session and enters the app | Frontend + backend running against the test instance; test account | Open `/login`, enter credentials, submit | Request reaches Flask and returns 200; `ice-track.session` written to localStorage with tokens; redirected to `/dashboard`; sidebar shell renders | REQ-002, REQ-004 |
| IT-004 | React signup page ↔ Flask API ↔ Supabase | Complete signup flow creates the account and auto-signs in | Both servers running; unique test email | Open `/signup`, fill all fields, submit; then repeat with the same email | First run: 201 → session stored → lands on `/dashboard` without a separate login. Repeat: 409 surfaced as "An account with that email already exists" | REQ-001, REQ-011 |
| IT-005 | Flask API ↔ Postgres (schema) | Inventory endpoint reads the real database schema | Seeded rows in `inventory_items` | `GET /api/inventory` | 200 with the seeded rows. **Expected to fail today** — endpoint queries `Inventory` but the table is `inventory_items` (risk R-005); passing this test is the exit criterion for that fix | REQ-007 |
| IT-006 | React route guard ↔ Flask API authentication | Unauthenticated access is rejected at both layers | Cleared localStorage (no session) | Visit `/dashboard` directly; then call a data API endpoint with no token | Frontend immediately redirects to `/login`; API returns 401 with a JSON error. **API half is blocked** until JWT validation lands (risk R-002) — the frontend half runs today | REQ-002, REQ-003, REQ-011 |
| IT-007 | SQL migrations ↔ Postgres (schema) | The C1 forward migration applies cleanly on top of the baseline migration | Empty scratch database `ice_track_c1_test`; `backend/db/init/01_schema.sql` then `02_20261202_c1_schema_expansion.sql` | `bash backend/db/verify/verify_c1_schema.sh` (step 2) | The baseline applies with no error, then the C1 migration applies with no error; 17 tables and 10 enums exist afterwards | REQ-011 |
| IT-008 | SQL ↔ Postgres (schema) | A customer holds distinct shipping and billing addresses and a preferred/OK/shaky status | Seeded org, profile, customer with one shipping and one billing address row | harness step 3 (`c1_assertions.sql`) | The customer round-trips with distinct addresses and `status='preferred'`; a hyphenated name is stored verbatim; `'vip'` is rejected by the enum; a second shipping address is rejected | REQ-005 |
| IT-009 | SQL ↔ Postgres (schema) | An inventory change records which user made it and when, and preserves the history of removals | Seeded flavor, container size, and an item whose opening balance is added as a receipt movement | harness step 3 | The ledger row carries the actor, the timestamp, the signed delta and the disposition; on-hand drops by 3 and equals `sum(quantity_delta)`; deactivating the item keeps the ledger row | REQ-007 |
| IT-010 | SQL ↔ Postgres (schema) | Available stock is distinguishable from stock committed to unfilled orders | The same item, with `quantity_committed` set | harness step 3 | `quantity_available` equals on-hand minus committed; committing more than on-hand raises a check violation; the conditional-update pattern C3 reserves stock with refuses a reservation when nothing is available | REQ-006, REQ-007 |
| IT-011 | SQL ↔ Postgres (schema) | A planned receipt has an expected date and can be converted to actual stock | A planned receipt of 12 units against the same item | harness step 3 | A receipt without an expected date is rejected; conversion flips the status to `received`, records the received quantity and time, adds the stock, and writes a linked receipt movement; a second conversion raises | REQ-007 |
| IT-012 | SQL migrations ↔ Postgres (schema) | The rollback restores the baseline schema, and the migration re-applies over it | The migrated scratch database | harness steps 4–5 | The rollback drops the five new tables, the five new enums, both functions and every new column, and restores `customers.address_line_1`; the baseline assertions pass; the forward migration re-applies cleanly over the rolled-back database and the assertions pass again | REQ-011 |

| IT-013 | SQL ↔ Postgres (schema) | The C4 forward migration applies cleanly on top of the baseline and C1 | The migrated scratch database | harness step 3 | The seven new tables, the two new enums and the added columns exist; the migration applies with no error | REQ-008 |
| IT-014 | SQL ↔ Postgres (schema) | A shipment carries boxes, a per-box method and vendor, a destination snapshot and a rate-derived cost | A shipment with one box on an order line | harness step 4 | The box rows carry the method, the vendor and the cost; `shipments.shipping_cost` equals the box cost; the snapshot columns match the address at creation time | REQ-008 |
| IT-015 | SQL ↔ Postgres (schema) | The catalogue is org-scoped and region-aware | Two organizations, two regions, methods, vendors and rates | harness step 4 | A second organization may keep a method with the same name; the same name twice in one organization is refused; a vendor whose shipping type differs from the method's is not authorized for it | REQ-008 |
| IT-016 | SQL ↔ Postgres (schema) | A loss/damage record persists a linked trouble ticket | A shipment with a damaged box | harness step 4 | The loss/damage row and the `trouble_tickets` row are both written and linked, and the ticket keeps its generated `ticket_number` | REQ-009 |
| IT-017 | SQL ↔ Postgres (schema) | Retention holds the shipment until the later of delivery and payment, plus 30 days | A shipment with no milestone; one delivered but unpaid; one 10 days old; one 40 days old | harness step 4 | Every delete inside the window raises with SQLSTATE `ICE01`; a delete 40 days past the later milestone succeeds; the `orders → shipments` cascade is refused the same way while the shipment is held | REQ-008 |
| IT-018 | SQL ↔ Postgres (schema) | The C4 rollback restores the C1 shape | The migrated scratch database | harness steps 4–5 | The new tables, enums, columns, indexes and the retention trigger are gone; the global tracking-number constraint is back; the C1 objects are untouched; the C1 assertions still pass; the forward migration re-applies cleanly and the assertions pass again | REQ-011 |
| IT-019 | SQL migrations ↔ Postgres (schema) | The C3 forward migration applies cleanly on top of the baseline, C1 and C4 | Scratch database `ice_track_c3_test` | `bash backend/db/verify/verify_c3_schema.sh` (steps 2–5) | The nine new `orders` columns, `inventory_reservations` and `order_payments` exist; the reservation and payment constraints hold; the rollback restores the C4 shape and the migration re-applies (ORD-010/015) | REQ-006 |
| IT-020 | Flask API ↔ Postgres (concurrency) | Two simultaneous reservations cannot both consume the same available stock | An item with 10 on hand; two threads reserving 7 each | `test_c3_concurrency.py` with `TEST_DATABASE_URL` | Exactly one reservation succeeds; `quantity_committed` = 7 and `quantity_available` = 3 (ORD-010) | REQ-006, REQ-007 |
| IT-021 | React ↔ Flask ↔ Postgres | Verify internal ticket creation | Admin account | Manually create an internal ticket | Ticket is saved with the employee as the reporter | REQ-009, TKT-001/002/008 |
| IT-022 | React ↔ Flask ↔ Postgres | Verify customer-facing ticket creation | Harbor Creamery customer | Create a customer-facing ticket | Customer is identified as the reporter instead of the operator | REQ-009, TKT-003 |
| IT-023 | Trouble ticket lifecycle | Verify status transitions | Existing open ticket | Change status to Being worked, then Closed, and enter resolution | Status, resolution, and resolved date are saved | REQ-009, TKT-004 |
| IT-024 | Trouble ticket query | Verify search and filtering | Multiple tickets with different values | Filter by customer, problem type, status, reported date, and resolved date | Only matching tickets are returned | REQ-009, TKT-009 |
| IT-025 | Problem guide ↔ Trouble tickets | Verify typical problems and recommended actions | Admin account | Create a typical problem and two recommended actions | Problem and associated actions appear during ticket creation | REQ-009, TKT-005/006 |
| IT-026 | Order entry ↔ Trouble tickets | Verify shortage ticket generation | Product with 60 available cases | Attempt to order 61 cases and request a trouble ticket | Ticket is generated with customer and shortage details | ORD-011, TKT-007 |
| IT-027 | Inventory ↔ Trouble tickets | Verify automatic spoilage ticket generation | Chocolate Quart Case | Remove 5 cases using the spoilage disposition | Trouble ticket is automatically generated and linked to inventory | INV-009, TKT-007 |
| IT-028 | Shipment tracking ↔ Trouble tickets | Verify automatic shipment damage ticket generation | Existing sample shipment | Record a damaged shipment box with a $100 cost | Trouble ticket is automatically generated and linked to the shipment and order | SHP-009, TKT-007 |
| IT-029 | Docker ↔ Postgres ↔ Application | Verify data persistence | Previously created test records | Restart Docker containers and sign back in | Tickets, resolutions, problem lists, and inventory changes persist | REQ-009, REQ-011 |

**Sequencing:** IT-001 → IT-002 establish the backend against the test instance; IT-003 → IT-004 add the UI layer on top; IT-005 and IT-006 are independent checks that gate the inventory fix (R-005) and API authentication work (R-002) respectively. **IT-007–IT-012** (added 12/02/26 with ticket C1) and **IT-013–IT-020** (C4 and C3) are independent of the rest: they exercise the schema directly against a scratch database in the Compose `db` container and need neither the backend nor the frontend running. IT-020 additionally exercises the reservation predicate under real concurrency.

### 8.f. Integration Test Review Notes *(Optional)*

- First run 10/29/26 (Aaron): the full stack holds together — signup → `auth.users` (pre-confirmed) → `profiles` trigger → login → UI session → route guard is one unbroken chain end-to-end. The auth contract implemented in commit `c568b28` behaves identically against a fresh database as in mocks.
- Both planned-to-fail tests failed for the *right* reasons: IT-005 reproduced the `Inventory` / `inventory_items` mismatch (PGRST205), and IT-006's API probe showed a data endpoint accepting requests with no token at all — R-002 is a confirmed live gap, not a hypothetical one.
- Environment notes for the next tester: use `supabase start` from `config.toml` and point a **throwaway** `.env` at `localhost:54321`; never run these against the hosted project (that is what caused R-009). On this machine port 5000 on the host is claimed by macOS AirPlay, so run the test backend on an alternate port (5050 worked); Vite binds IPv6-only, so Playwright should target `localhost`, not `127.0.0.1`. **Update 12/01/26:** with Supabase removed (DEC-005), the environment is now `docker compose up -d db` + `DATABASE_URL=postgresql://ice_track:ice_track_dev@localhost:5432/ice_track`; the AirPlay port-5000 note still applies (5001 worked for the migration's end-to-end checks).
- Retest scope after fixes: IT-005 (single endpoint, minutes), IT-006 API half (once JWT validation lands, assert 401 JSON on tokenless calls), and rerun IT-001/IT-002 after any migration changes.
- **Environment notes for IT-007–IT-012 (12/02/26):** run `bash backend/db/verify/verify_c1_schema.sh` from the repo root with `docker compose up -d db` already running. The harness creates and drops its own scratch database (`ice_track_c1_test`) inside the `db` container and never touches the development database; it refuses to drop any database whose name does not match `^ice_track_.*_test$`. **No `psql` on the host is required** — every script is piped into the container's `psql` over stdin, so the check works on a machine with only Docker installed. For the pytest front end (`backend/tests/test_c1_schema.py`), create the scratch database first and export `TEST_DATABASE_URL`; without it the module is skipped. The AirPlay port-5000 note from above still applies if you drive the API from the host — reach the backend from inside the Compose network (`http://backend:5000`) instead of `127.0.0.1:5000`.

### 8.g. Integration Test / Retest Results

First execution **10/29/26** on build `c568b28`, tester Aaron, against the local test stack from 8.e: `supabase start` (project `cookies-n-cream-current`, initial migration applied), test backend on port 5050 pointed at the local instance, test Vite instance on port 5175 (`VITE_API_URL` → test backend), Playwright 1.63 headless Chromium. Unique test emails (`it001+…@example.com`, `it004+…@example.com`), no live team data touched. **IT-001–IT-004 and the IT-006 frontend half passed; IT-005 failed exactly as predicted (R-005); the IT-006 API half confirmed R-002.**

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| IT-001 | c568b28 | 10/29/26 | Aaron | `POST /api/signup` → 201 with full session block; `auth.users` row pre-confirmed (`email_confirmed_at` set immediately); `profiles` row created by the trigger with `full_name="Integration Tester"`, `role=member` | Pass |  |  |
| IT-002 | c568b28 | 10/29/26 | Aaron | Correct password → 200 with `user` + `access_token`/`refresh_token`/`expires_at`/`token_type`; wrong password → 401 `Invalid email or password` | Pass |  |  |
| IT-003 | c568b28 | 10/29/26 | Aaron | Login page submitted the IT-001 credentials → redirected to `/dashboard`; `ice-track.session` written to localStorage with all four token fields; sidebar nav rendered | Pass |  |  |
| IT-004 | c568b28 | 10/29/26 | Aaron | Signup form → 201 → auto sign-in landed on `/dashboard` with session stored, no separate login; repeated same email → 409 surfaced as "An account with that email already exists", stayed on `/signup` with no session | Pass |  |  |
| IT-005 | c568b28 | 10/29/26 | Aaron | Precheck: `inventory_items` table reachable on the local instance. `GET /api/inventory` → **500** `Could not find the table 'public.Inventory' in the schema cache (PGRST205)` — predicted failure reproduced | **Fail (expected)** | R-005 | Fix merged (`61f872e`, 11/22/26): query renamed to `inventory_items`, unit-tested — live retest against the test database pending |
| IT-006 | c568b28 | 10/29/26 | Aaron | Frontend half: direct `/dashboard` visit with cleared localStorage → immediate redirect to `/login`. API half: data endpoint called with no token was **not rejected with 401** (responded 500 via the R-005 table bug) — no authentication is enforced, confirming R-002 rather than being blocked by it | Frontend: Pass / API: **Fail** | R-002 | JWT verification merged (`61f872e`, 11/22/26): tokenless calls are now 401 in unit tests — live retest of both halves pending |

**Second execution 12/02/26** for ticket C1, tester Aaron, against the local Compose `db` container: `bash backend/db/verify/verify_c1_schema.sh`. The harness applied the baseline migration and the C1 forward migration to the scratch database `ice_track_c1_test`, ran the acceptance assertions, applied the C1 rollback, checked the baseline was restored, then re-applied the migration and re-ran the assertions. **IT-007–IT-012 all passed.** The same assertions were also run through pytest (`backend/tests/test_c1_schema.py`) with `TEST_DATABASE_URL` pointing at a throwaway database: **1 passed**. The default offline suite was re-run in the same session: **71 passed, 1 skipped** (the skip is the schema test). The migration was then applied to the development database and the live API checked: `GET /api/health` → 200 `{"status":"ok"}`, and `GET /api/inventory` with a real bearer token → 200 `{"data":[]}` against the migrated table.

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| IT-007 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | Baseline applied to `ice_track_c1_test` with no error; the C1 migration then applied with no error; 17 tables and 10 enums present afterwards — as expected | Pass | — | — |
| IT-008 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | Customer stored with `status='preferred'` and distinct shipping/billing addresses; the name `Mary-Jane Smith-Lee` stored verbatim; `'vip'` rejected with `invalid_text_representation`; a second shipping address rejected with `unique_violation` — as expected | Pass | — | — |
| IT-009 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | Ledger row written with `created_by`, `occurred_at`, `quantity_delta=-3`, `disposition='defective'`; on-hand 10 → 7 and equal to `sum(quantity_delta)`; the row survives deactivating the item — as expected | Pass | — | — |
| IT-010 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | `quantity_available` = 3 for on-hand 7 / committed 4; committing 99 raised `check_violation`; a reservation of the last 3 units succeeded and the next one updated 0 rows — as expected | Pass | — | — |
| IT-011 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | Receipt without `expected_date` rejected with `not_null_violation`; conversion set status `received`, `received_quantity=12`, `received_at`, on-hand 7 → 19, and wrote a linked `receipt` movement; a second conversion raised `check_violation` — as expected | Pass | — | — |
| IT-012 | C1 (`feature/c1-schema-expansion`) | 12/02/26 | Aaron | Rollback removed the five new tables, the five new enums, both functions and every new column, and restored `customers.address_line_1`; the baseline assertions passed; the forward migration re-applied over the rolled-back database and the assertions passed again — as expected | Pass | — | — |

| IT-013 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | The C4 migration applied cleanly on top of the baseline and C1; the seven new tables, two new enums and every added column were present — as expected | Pass | — | — |
| IT-014 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | The box carried the method, vendor and cost; `shipments.shipping_cost` equalled the box cost; the snapshot matched the address — as expected | Pass | — | — |
| IT-015 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | A second organization kept a same-named method; a duplicate name in one organization was refused; a type-mismatched vendor was not authorized — as expected | Pass | — | — |
| IT-016 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | The loss/damage row and the trouble ticket were both written and linked, and the ticket kept its generated `ticket_number` — as expected | Pass | — | — |
| IT-017 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | Every delete inside the window raised `ICE01`; the delete 40 days past the later milestone succeeded; the order cascade was refused while the shipment was held — as expected | Pass | — | — |
| IT-018 | C4 (`feature/c4-shipments-module`) | 12/02/26 | Aaron | The rollback removed the new tables, enums, columns, indexes and trigger, restored the global tracking-number constraint, left the C1 objects untouched, passed the C1 assertions, and the migration re-applied cleanly — as expected | Pass | — | — |

**Third execution 12/02/26** for ticket C3, tester Aaron, against the local Compose `db` container: `bash backend/db/verify/verify_c3_schema.sh` applied the baseline, C1, C4 and C3 migrations to `ice_track_c3_test`, ran the assertions, applied the C3 rollback, checked the C4 shape, then re-applied and re-ran the assertions. **IT-019 passed.** `backend/tests/test_c3_concurrency.py` was then run with `TEST_DATABASE_URL` against a throwaway database: two simultaneous 7-unit reservations against 10 available — exactly one succeeded, leaving `quantity_committed = 7` and `quantity_available = 3` — **IT-020 passed (2 tests)**. The migration was applied to the development database and a live walkthrough run: an order of 3 units was created (tampered `total_amount` ignored; subtotal $75.00), a partial shipment of 2 consumed exactly 2 reservations (committed 3 → 1, order derived `partially_shipped`, shipping $42.50, total $117.50), cancelling released the remaining 1 (committed 1 → 0) and billed the incurred $42.50, and a recorded payment synced `payment_received_at` to the order and its shipment.

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| IT-019 | C3 (`17-order-entry-…`) | 12/02/26 | Aaron | The C3 migration applied cleanly on top of the baseline, C1 and C4; the nine new `orders` columns, `inventory_reservations`, `order_payments` and the `reservation_status` enum were present; the reservation/payment constraints held; the rollback restored the C4 shape and the migration re-applied — as expected | Pass | — | — |
| IT-020 | C3 (`17-order-entry-…`) | 12/02/26 | Aaron | Two concurrent 7-unit reservations against 10 available: exactly one succeeded; `quantity_committed` ended at 7 and `quantity_available` at 3 — as expected | Pass | — | — |


**Two defects the harness caught during development**, both fixed before the ticket was closed: an opening balance written directly to `inventory_items.quantity_on_hand` left the ledger and the counter disagreeing (the opening balance has to be a `receipt` movement), and the deactivation check was written in the direction "inactive implies a deactivation timestamp", which made the rollback-then-re-apply round trip fail.

**Manual integration testing (12/02/26, ticket C5 — Trouble Ticket Management):** Nico performed end-to-end manual testing through Chrome against the locally hosted PostgreSQL database using Docker Compose. Testing covered internal and customer-facing ticket creation, lifecycle transitions, filtering, administrator-maintained problem lists, recommended actions, cross-module ticket generation, and database persistence.

| Test ID | Build/version | Execution date | Tester | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|---|---|:---:|---|---|
| IT-021 | C5 (`Nico`) | 12/02/26 | Nico | Successfully created internal ticket #1 with Dev Admin as the reporter and no associated customer. | Pass | — | — |
| IT-022 | C5 (`Nico`) | 12/02/26 | Nico | Successfully created customer-facing ticket #2 with Harbor Creamery identified as the reporting customer. | Pass | — | — |
| IT-023 | C5 (`Nico`) | 12/02/26 | Nico | Verified ticket lifecycle transitions, resolution text, and resolved date. | Pass | — | — |
| IT-024 | C5 (`Nico`) | 12/02/26 | Nico | Verified individual and combined filters by customer, problem type, status, reported date, and resolved date. | Pass | — | — |
| IT-025 | C5 (`Nico`) | 12/02/26 | Nico | Created Damaged Shipment as a typical problem and added two recommended actions. Both actions appeared when selecting the problem during ticket creation. | Pass | — | — |
| IT-026 | C5 (`Nico`) | 12/02/26 | Nico | Requested 61 Chocolate Quart Cases with only 60 available. The system displayed the shortage and expected receipt date. Ticket #4 was generated upon request with the correct customer and quantities. | Pass | — | — |
| IT-027 | C5 (`Nico`) | 12/02/26 | Nico | Removed 5 Chocolate Quart Cases due to spoilage. Ticket #5 was automatically generated with the inventory reference, reporter, quantity, and description. | Pass | — | — |
| IT-028 | C5 (`Nico`) | 12/02/26 | Nico | Recorded shipment damage with a cost of $100. Ticket #6 was automatically generated with references to the original order and shipment. | Pass | — | — |
| IT-029 | C5 (`Nico`) | 12/02/26 | Nico | Restarted the Docker containers and verified that previously created tickets and application data persisted. | Pass | — | — |

---

## 9. Risk Status and Open Issues

> [!warning] Living Section
> Update risks, unanswered questions, and resolution plans in subsequent deliverables.

| Risk / issue ID | Description | Category | Probability | Impact | Priority | Mitigation / resolution plan | Owner | Target date | Status |
|---|---|---|---|---|---|---|---|---|---|
| R-001 | All 8 tables have row-level security **enabled with no policies**, and the backend's `service_role` key bypasses RLS entirely — until policies exist, any client-side access is denied outright, and a leaked secret key would expose every table. Blocked on the admin/member permissions being defined (REQ-003). | Security | Medium | High | High | Define the admin/member permission matrix per entity, then write RLS policies in a new timestamped migration. Keep `service_role` backend-only (`.env` is gitignored, never sent to the frontend). **Update 11/27:** matrix decided — see DEC-002/DEC-002b in `meeting-notes/DECISIONS.md`; members are customer organizations with own-organization-only record visibility. **Closed 12/01/26 (B1):** access control is enforced in the API layer instead of RLS (DEC-005 — the backend is the only DB client; the DEC-002 revision records this supersession): per-request profile checks, `require_role`, org-scoped queries, plus an `organizations` tenancy layer. RLS itself stays dropped by design. | Alex (permissions) / Nico (policies) | Week 3 | Closed (B1, 12/01/26) |
| R-002 | API endpoints (e.g. `GET /api/inventory`) have no server-side authentication, and Flask runs with wide-open CORS (`CORS(app)`) — any origin can call any endpoint today. Harmless while only auth endpoints exist, but becomes a data-exposure risk the moment real records are served. | Security | High | High | High | Validate Supabase JWTs on protected routes (the reserved `SUPABASE_JWKS_URL` is for exactly this) and restrict CORS to the frontend origin. **Update 12/01/26:** auth is now local (`login_required` resolves session tokens against the `sessions` table — no Supabase JWTs); same protection, simpler mechanism. **Closed 12/01/26 (B1):** the remaining role-based 403 checks are implemented (`require_role` + per-request profile loads) and verified end-to-end (member → admin op = 403, deactivation bars the next request). New data endpoints must stack `login_required` + `require_role` per the matrix. | Tony / Nico | Week 3 | Closed (B1, 12/01/26) |
| R-003 | Sessions are stored in `localStorage` with **no refresh flow** — once `expires_at` passes, users hit a dead session, and a token in `localStorage` is readable by any injected script (XSS). | Technical | High | Medium | Medium | Implement the refresh-token flow (TODO in `frontend/src/lib/auth.js`) before login/signup are called done; revisit httpOnly cookies as a hardening step before launch. **Decision 12/01/26 (A2):** no refresh flow — an expired session signs the user out gracefully to `/login?reason=expired`, and expiry/idle are enforced on both sides. The XSS exposure of a localStorage token remains a residual, accepted for a local-only deliverable. | Aaron | Week 3 | **Closed (A2, 12/01/26)** — refresh intentionally not built; residual XSS exposure accepted and recorded in R-018 |
| R-004 | Requirements call for administrator-issued invitations (REQ-001, UC-01), but the shipped flow is open self-service signup — requirements and implementation have diverged. | Requirements / Scope | High | Medium | Medium | Either build the invitation flow before auth is declared complete, or get stakeholder sign-off to re-scope REQ-001 as self-service signup for this deliverable. **Update 11/27:** decided — build the invitation flow (option A); open signup is removed. See DEC-003 in `meeting-notes/DECISIONS.md`. | Alex / Aaron | Week 3 | Closed (DEC-003, 2026-11-27) |
| R-005 | `GET /api/inventory` queries a table named `Inventory`, but the schema defines `inventory_items` — the endpoint returns 500 whenever it is exercised against the real database. | Quality | High (when used) | Low | Low | Rename the query to `inventory_items`; guard the mismatch with tests. **Done 11/22/26 (commit `61f872e`, PR #22):** query renamed and unit tests assert the table name. **Closed 12/01/26:** live read verified against the real database during the B1 end-to-end checks (200 as both admin and member). | Tony | Week 3 | Closed |
| R-006 | Alex's shipment-tracking branch diverged before the route restructure and shadcn adoption (own navbar, own CSS, old routes) — merging it as-is would create a second navigation and conflict with `AppLayout`/`NAV_ITEMS`. | Technical / Integration | Medium | Medium | Medium | Rebase `Alex---Shipment-Tracking-page` onto current `main`; port the sketch's content into `AppLayout` + shadcn components instead of carrying parallel styles. | Alex / Aaron | Week 3 (before merge) | **Closed 12/02/26 (C4):** the branch was not merged; the shipment page was rebuilt inside the current `AppLayout` shell with the shadcn components and the `NAV_ITEMS` sidebar, so the sketch's content is preserved without its parallel navigation. The branch is now redundant and can be deleted. |
| R-010 | **C4's two order-dependent acceptance criteria cannot be completed until C3 lands**: a partial shipment consuming order reservations (leaving the rest reserved) and ORD-014 (billing shipping charges already incurred when a shipped order is modified or cancelled). C3 has no order API, no `inventory_reservations` table and no payment-date column. | Requirements / Scope | Medium | High | High | C4 ships the data both need — `shipment_box_items.quantity` (the shipped quantity per order line) and the rate-derived `shipments.shipping_cost` — so C3 only has to add the reservation and billing transactions, without redesigning the shipment model. Until then, the criterion is recorded as **blocked on C3** in the ticket, the notebook and the traceability CSV rather than marked met. | Aaron | Week 4 | Resolved (C3, 12/02/26) — `POST /api/shipments` consumes reservations for the shipped quantity and `PATCH`/`cancel` bill incurred shipping (ORD-014) |
| R-011 | **The C4 interpretations of the open decisions may need revisiting**: DEC-007 (rates and incurred charges), DEC-009 (payment milestones), DEC-010 (status transitions) and DEC-011 (regions, vendors, rates, per-box methods) were all still open when C4 was built, so DEC-021 and DEC-022 record interim interpretations. | Requirements / Scope | Medium | Medium | Medium | The interpretations are recorded in DEC-021/DEC-022 with the open decisions they stand in for, and each affected ticket (C3, C5, C6) names the one it would revise. Revisit when DEC-007/009/010/011 are decided. | Aaron | Week 5 | **Open (accepted)** — DEC-021/022/023 are the shipped interpretations; C3/C5/C6 built on them without rework. Residual risk is a future policy change, not a delivery defect. |
| R-007 | UT-012–UT-032 target endpoints that do not exist yet (logout, auth guards, roles, invitations, customers, orders). Defects could slip through those areas. | Quality | Medium | Medium | Medium | Track implemented vs. planned explicitly (done in §8.b); pair every new endpoint with its planned test rows in the same PR. | Patricia | Week 5 | **Closed (12/03/26)** — every endpoint the plan named now exists and has tests: 455 backend pytest cases + 39 frontend vitest cases pass; §8.d records the progression 32 → 45 → 55 → 71 → 218 → 291 → 455. |
| R-008 | Local and hosted Supabase configurations drifted: `config.toml` disables email confirmations locally, but the hosted project has them on — this already caused the "confirm email" bug during signup testing. | Configuration | Low | Medium | Low | **Closed 12/01/26:** Supabase removed entirely (DEC-005) — self-managed auth has no hosted/local configuration to drift. | Nico | Done | Closed (migration) |
| R-009 | User accounts created before the admin-API change exist on the hosted project as unconfirmed and cannot log in (observed during live testing 10/29). | Operations | Low | Low | Low | **Closed 12/01/26:** the hosted project is abandoned (DEC-005, local Postgres, fresh schema) — the affected accounts are moot. | Aaron | Done | Closed (migration) |
| R-012 | **Inventory has no write/maintenance surface.** The schema and ledger are complete and the read/removal/report paths work, but there is no API or UI to create or retire an item, add stock directly, convert a planned receipt, show committed stock, or inspect the movement log (INV-002–INV-008). The inventory module cannot be operated from the app alone. | Requirements / Scope | High | High | High | Highest-priority follow-up: add `POST/PATCH/DELETE /api/inventory`, planned-receipt list/create/receive (calling the existing `receive_planned_receipt()`), a movement-log endpoint, and the matching Inventory screens. The data model and tests already exist; this is a UI/API layer, not a redesign. | Aaron | Next increment | **Open** — recorded as gap 1 in §6.b |
| R-013 | **Flavor and container-size lists are read-only.** `product_flavors` and `container_sizes` have admin columns but only `GET /api/flavors`; admins cannot add, rename, reorder, or retire values (ORD-004, INV-001). Values come from the seed only. | Requirements | High | Medium | High | Add admin CRUD routes and a settings screen for both catalogues, reusing the shipping-catalogue admin pattern. | Matthew | Next increment | **Open** — gap 2 |
| R-014 | **Shipment lifecycle timestamps are never written.** `shipped_at` and `delivered_at` exist, are serialized and displayed, but no runtime code sets them; only the demo seeder does. Consequently the shipped-date search matches nothing, the "Shipped" column on the shipped-not-delivered report is blank, and the ready-to-ship report filters `orders.status = 'ready_to_ship'`, which no real order reaches (SHP-002/007/012/013). The event endpoint (`POST /api/shipments/<id>/events`) also writes `shipments.status` directly, bypassing the allowed-transition table in `shipment_logic`, so an admin can jump from `packed` to `delivered`. Retention still satisfies "at least 30 days" because the guard holds indefinitely when a milestone is missing. | Correctness | High | Medium | High | Stamp `shipped_at` on the transition to `shipped` and `delivered_at` on the transition to `delivered`; route the event endpoint through the allowed-transition table; derive ready-to-ship from reservation/shipment state or add an order-status transition. Extend the shipment tests to assert the timestamps instead of pre-populating them. | Aaron | Next increment | **Open** — gap 3/4 |
| R-015 | **Reshipment and catalogue editing are not operable.** The reshipment self-FK and validation exist but no form renders the selector and no report lists reshipments (SHP-010); `updateCatalogueEntry` exists but the Shipping Settings UI only creates and deletes, so an in-use vendor's rating or rate cannot be corrected (SHP-004/005/006). | Requirements | Medium | Medium | Medium | Render the reshipment selector on the shipment form and link the loss/damage record to its replacement; wire the existing update call into Shipping Settings. | Alex | Next increment | **Open** — gap 5/6 |
| R-016 | **Order-form fidelity and invoice completeness.** Orders are entered in inventory units, not cases (ORD-003); the client mock-up has no recorded evaluation/revised design (ORD-007); the form shows shipping as a `$0` placeholder and total = subtotal because shipping is rate-derived only once a shipment exists (ORD-005/006); the printed order lacks amount due, due date, and invoice number (ORD-013). | Requirements | Medium | Medium | Medium | Record the mock-up review in §7.g; show a rate-based estimate or an explicit "incurred at shipment" note; add an invoice view/report with amount due and terms. | Matthew / Aaron | Next increment | **Open** — gap 7/8 |
| R-017 | **Print, help and message coverage is not universal.** Print/preview exists on Customers, Orders, all reports and Trouble Tickets but not Inventory, Dashboard, Shipments list/detail, settings, invitations or Account; field help covers customer/order fields only; there is no standardized system-message component (GEN-017, GEN-019–GEN-023). | Requirements | Medium | Low | Medium | Extend the shared print header and `ScreenHelp` to every screen; add a shared message/toast component; expand field help. | Matthew | Next increment | **Open** — gap 9/10 |
| R-018 | **Configuration and residual security exposure.** The idle interval is env-controlled (default 300 s) but not user-configurable in the UI (GEN-008); the per-process `last_activity` map assumes a single backend worker; a session token remains readable in `localStorage` (R-003 residual). | Security / Configuration | Medium | Medium | Medium | Expose the interval as an admin validation setting and read it client-side; move the idle map to the database or a shared store before multi-worker deployment; consider httpOnly cookies for a non-local deployment. | Aaron | Before LAN deployment | **Open** |
| R-019 | **No performance or load evidence.** The 5-second commit target (GEN-002) and multi-user LAN operation (GEN-003) are unimplemented as verified requirements: no timing instrumentation, no load test, and the host's AirPlay service occupies port 5000, so the team reaches the API on `192.168.64.2:5000`. | Performance / Operations | Medium | Medium | Medium | Add request-timing middleware and a small load/concurrency test around order create/reserve and shipment create; document the alternate-port/LAN setup. | Patricia | Next increment | **Open** — gap 12 |
| R-020 | **Minor reporting/audit gaps.** The open-ticket summary groups by priority and problem type but not by date reported or date closed (TKT-010); `ticket_status_history`, `order_items` and `shipment_box_items` do not record the acting user (GEN-006); the lost/damaged date filter compares a timestamptz to midnight and drops part of the final day; and the shipment status control is admin-only in the UI even though members may set `delivered`/`delayed` through the API. | Quality | Low | Low | Low | Add `group_by=reported/problem_type/closed`, add actor columns where the class requires "all transactions", and use `< date + 1 day` for range ends. | Nico / Aaron | Next increment | **Open** — gap 13 |
| R-021 | **The independent tester's §10.d report was not received.** The course template asks for 10.d from the team that independently tested the system; no such report exists in the repository or was supplied. | Deliverable / Documentation | Medium | High | High | §10.d records the team's own final system-test execution with live evidence and explicitly marks its provenance. If an independent report arrives, append it without changing 10.a–10.c. | Patricia | Before submission | **Open** — provenance disclosed in §10.d |

**Risk summary (12/03/26):** 21 records — **10 closed or resolved** (R-001–R-010) and **11 open** (R-011 and R-012–R-021). Three are delivery-critical: R-012 (no inventory write surface), R-014 (shipment lifecycle timestamps and readiness), and R-021 (independent-test provenance). None blocks the delivered milestone; R-012 and R-014 are the first work of the next increment. Probability/impact are assessed for the remaining work, not for the delivered build.

### Areas Needing Further Analysis (Final)

All analysis items carried from the earlier deliverables are resolved; the list below records their disposition and the three areas that still need work.

- **Resolved — permissions and tenancy (R-001):** DEC-002/DEC-002b revised to an organization model (B1). `organizations`, `profiles.org_id`, `require_role` and org-scoped queries enforce access in the API layer; RLS stays dropped because the backend is the only DB client (DEC-005).
- **Resolved — idle timeout (GEN-008):** DEC-004 fixes a 5-minute default, reset by any authenticated request, shared across tabs. The server reads `SESSION_IDLE_TIMEOUT`; the client guard and countdown badge match it. Making the interval admin-editable is R-018.
- **Resolved — session storage/refresh (R-003):** no refresh endpoint by design (A2); expiry signs out gracefully. The localStorage-token XSS exposure remains an accepted residual (R-018).
- **Resolved — deployment target:** local-only by decision (DEC-005); Docker Compose runs Postgres, Flask and Vite. There is no hosting target.
- **Resolved — naming and wildcard syntax:** `inventory_items` is used everywhere; DEC-020 defines `*`/`?` wildcards translated to a bound `ILIKE`.
- **Open — inventory operations model (R-012/R-013):** the largest remaining analysis is the user-facing write model for inventory: who may create/retire items, whether receiving is one step or two (planned → actual), how committed stock is presented, and which disposition history is shown with its order number. The schema supports all of it; the screens/API do not exist.
- **Open — shipment lifecycle transitions (R-014):** define exactly which transition stamps `shipped_at` and `delivered_at`, whether "packed" is shippable, and how ready-to-ship is derived (order status vs. reservation + shipment state). This also decides whether a packed-only cancel should bill shipping.
- **Open — performance and LAN deployment (R-019):** define the transaction boundary to measure for GEN-002, add timing middleware, and document the multi-user LAN path (the dev host reaches the API at `192.168.64.2:5000` because AirPlay owns `127.0.0.1:5000`).

### Unanswered Questions (Final)

All questions carried into the final increment are resolved. The two that remain are product decisions for a future increment, not delivery blockers.

- [x] Do we keep self-service signup alongside the invitation flow, or does it replace one? (R-004) — **Answered 11/27 (DEC-003):** invitations replace open signup; `/api/signup` returns 410.
- [x] Must the backend validate requests before any non-auth data endpoint goes live? (R-002) — **Resolved 11/22/26 (A1) and hardened 12/01/26 (B1):** every data route stacks `login_required` (and `require_role` where applicable); a member's admin request returns 403.
- [x] Which hosted Supabase auth settings do we standardize on? (R-008) — **Answered 12/01/26 (DEC-005):** Supabase removed; auth is self-managed locally.
- [x] Disposition of Alex's shipment branch (R-006) — **Closed 12/02/26 (C4):** the sketch was rebuilt inside the current shell; the branch was not merged and is redundant.
- [x] How is the idle interval configured? (GEN-008) — **Decided 11/27 (DEC-004):** 5-minute default, admin-configurable, any authenticated request resets it, one shared cross-tab timer. The admin UI control is not yet built (R-018).
- [ ] Should placement of a shipment (status `packed`) count as "shipped" for ORD-014 billing? Today `has_shipped` treats any rate-derived shipping cost as shipped, so cancelling a packed-but-never-dispatched order still bills shipping. This is a business-policy question for the client.
- [ ] Which date should the open-ticket summary group by — reported or closed — given that "open" tickets have no close date? (TKT-010) This needs a stakeholder definition before the report is extended (R-020).
- [ ] When a partially shipped order is cancelled, should the customer be billed the shipped-goods subtotal plus incurred shipping, or only the incurred shipping? Today `total_amount` is set to the incurred shipping alone, so goods already delivered become free (ORD-014 edge; recorded in §8.a).

---

## 10. Independent System Test

> [!important]
> Your team prepares **10.a–10.c** for your system. Include **10.d** from the team that independently tested your system.

### 10.a. Test Plan / Strategy

#### Objective and Scope

The independent system test verifies ICE TRACK against the class requirements at the **system level**: a running React SPA, Flask API and Postgres database, exercised through the public HTTP API and the browser, using the reproducible demo dataset (`make demo`). It complements — and does not repeat — the unit tests in §8.b (DB seam mocked) and the integration tests in §8.e (schema harness, concurrency, manual module walkthroughs). The system test targets the delivered requirement set (85 class requirement IDs) and records every clause it cannot satisfy, so a partial requirement stays visible.

#### Environment and Entry Criteria

| Item | Value |
| --- | --- |
| Build under test | `main` at `03eb5ec` (PR #50 merged), 12/03/26 |
| Runtime | Docker Compose: `db` (postgres:17-alpine, healthy), `backend` (Flask, host port 5000), `frontend` (Vite, host port 5173) |
| API base URL | `http://192.168.64.2:5000` — macOS AirPlay owns `127.0.0.1:5000`, so the LAN address is used (documented in R-019) |
| Dataset | Demo seed: 3 organizations, 12 staff accounts, 32 customers, 230 orders, 218 shipments and 73 tickets in the admin organization (plus two other organizations), inventory with flavours/sizes, planned receipts, the shipping catalogue and a 12-account staff |
| Accounts | `admin@dev.local` / `dev-admin-123` (admin); `member@dev.local` / `dev-member-123` (member) |
| Tools | `curl`, Python 3 `urllib`, pytest 9, vitest 5, ESLint 10, browser print preview, `backend/db/verify/verify_c1_schema.sh`, `test_c3_concurrency.py` |
| Entry criteria | All migrations applied; `/api/health` returns 200; demo login succeeds; backend suite green |
| Exit criteria | Every planned ST case executed; every failure recorded with a defect/risk ID; no untriaged Severity 1 defect |

#### Requirements Test Strategy

| Requirement ID | Test method | Test level/type | Tools required | Test data required | Planned test case(s) |
| --- | --- | --- | --- | --- | --- |
| REQ-001 (GEN-004, DEC-003) | Invitation create → accept → login; reused/expired token rejected | System / integration | curl, demo DB | Admin, unused email, invitation row | ST-011; UT-016–UT-023 |
| REQ-002 (GEN-004/007/008) | Bad password, tokenless request, logout revocation, expiry/idle | System / security | curl, browser | Admin + member accounts | ST-001, ST-002; UT-012–UT-015 |
| REQ-003 (GEN-005, DEC-002) | Member attempts admin-only operations; cross-org reads | System / security | curl as both roles | Admin, member, second org | ST-001, ST-011; UT-023 |
| REQ-004 (NB-002) | Dashboard aggregates match seeded counts | System | curl, browser | Demo dataset | ST-003 |
| REQ-005 (ORD-002, GEN-013/014/030) | Customer CRUD, hyphenated name, `*`/`?` search, address freeze | System | curl, browser | Demo customers + a shipment | ST-004; UT-024–UT-029; IT-008 |
| REQ-006 (ORD-001/003/005/006/008–016) | Multi-line order, server totals, reservation, shortage + ETA, limits, payment, cancel, invoices | System / integration | curl, browser, pytest | Demo inventory + customers | ST-005; UT-030–UT-041; IT-020, IT-026 |
| REQ-007 (INV-001–INV-010) | Inventory read, committed vs. available, removal → disposition + ticket, disposition report | System | curl, browser | Demo items; one removable item | ST-006; UT-033–UT-036; IT-027 |
| REQ-008 (SHP-001–SHP-014) | Shipment filters/detail, boxes, loss/damage + ticket, reshipment, retention, three reports | System / integration | curl, SQL harness, browser | Demo shipments; scratch DB for retention | ST-007, ST-008; IT-013–IT-018 |
| REQ-009 (TKT-001–TKT-013) | Ticket lifecycle, query by every required field, reports, CSV export, cross-module tickets | System / integration | curl, browser, spreadsheet | Demo tickets + problem guide | ST-009, ST-010; IT-021–IT-025 |
| REQ-010 (NB-002/NB-003) | Dashboard metrics; invitation list/create | System | curl | Admin | ST-003, ST-011 |
| REQ-011 (GEN-010–012/017–023) | Validation messages, help + field help + admin edit, value lists, print/preview | System / usability | browser, curl | Demo content; print preview | ST-012, ST-013, ST-014 |
| GEN-002 (performance) | Commit-to-response latency on a representative transaction | Performance | Timing middleware / load script | Representative order | Not executed — no instrumentation (R-019) |
| ORD-014 + SHP-011 | Post-shipment billing and 30-day retention | Integration | pytest, SQL harness | Scratch DB | IT-017; UT `test_order_logic` |
| GEN-006 (transaction labelling) | Actor/time present on create/change/removal | Inspection | SQL | Demo rows | ST-015 |

#### Informal Test-Planning Notes

- The system test is deliberately **read-mostly** against the demo dataset: it verifies every list, detail, report and export without mutating the presentation data. Mutating flows (order create, shipment create, ticket lifecycle, invitation acceptance) are covered by the integration tests already executed in §8.g and by the unit suite; ST-005 and ST-009 include only non-destructive probes (availability, filters, validation rejections).
- Negative paths are first-class: a 401/403/409/503 is an expected result, not an accident. Every ST case that expects a happy path also records at least one rejection.
- Known partial requirements are given ST cases that are expected to **fail** (ST-002 user-configured interval, ST-006 committed-stock display, ST-007 shipment-date filter). This is intentional: the system test must expose the gap rather than route around it.
- The AirPlay/port-5000 collision is an environment constraint, not an application defect; the plan records the workaround so a future tester does not misdiagnose it.

#### Test Plan Review Notes *(Optional)*

| Date | Reviewer(s) | Findings | Action items | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| 12/03/26 | Aaron (system-test author) | The first draft tested only happy paths and would have reported "pass" while three clauses were unmet. Added expected-failure cases for the known gaps and a negative case to every happy path. Also separated "system test" from the already-executed integration tests so results are not double-counted. | Add ST-002, ST-006 committed-stock assertion, ST-007 date-filter assertion; add GEN-006 inspection row | Aaron | Closed |

### 10.b. Test Procedures

#### Test Case Template

##### Test Case `ST-001` — Authentication, authorization and logout

| Field | Details |
|---|---|
| Description | Verify that credentials are validated server-side, that a protected endpoint rejects anonymous and bad-credential requests, that roles are enforced, and that logout revokes the token durably. |
| Requirements tested | REQ-002, REQ-003; GEN-004, GEN-005, GEN-007 |
| Preconditions | Stack running; demo admin and member accounts exist |
| Inputs / test data | `admin@dev.local` / `dev-admin-123`; `member@dev.local` / `dev-member-123`; one wrong password |
| Tools / environment | `curl` against `http://192.168.64.2:5000` |
| Expected result | `/api/health` 200; tokenless `/api/dashboard` 401; wrong password 401; admin login 200 with `session.access_token`; member create-invitation 403; member customer read 200; logout 204; reused token 401 |
| Pass/fail criteria | All seven status codes match; no token accepted after logout |

**Procedure:**

1. `GET /api/health` → expect 200 `{"status":"ok"}`.
2. `GET /api/dashboard` with no `Authorization` header → expect 401.
3. `POST /api/login` with the admin email and a wrong password → expect 401.
4. `POST /api/login` with the admin credentials → capture `session.access_token`; expect 200 and `user.role = admin`.
5. As the member, `POST /api/invitations` → expect 403.
6. As the member, `GET /api/customers` → expect 200.
7. `POST /api/logout` with the admin token → expect 204; repeat `GET /api/dashboard` with the same token → expect 401.

##### Test Case `ST-002` — Session expiry and idle timeout

| Field | Details |
|---|---|
| Description | Verify the DEC-004 idle timeout and expiry behavior on both server and client, and check whether the interval is user-configurable. |
| Requirements tested | REQ-002; GEN-007, GEN-008 |
| Preconditions | Stack running; browser signed in |
| Inputs / test data | `SESSION_IDLE_TIMEOUT` default 300 s; an idle browser tab |
| Tools / environment | Browser, `curl`, pytest `test_idle_timeout.py` |
| Expected result | Server returns 401 after the idle interval; client redirects to `/login?reason=expired`; the interval is **not** editable in the UI (expected failure for the user-defined clause) |
| Pass/fail criteria | Timeout and redirect pass; user-configurable interval fails |

**Procedure:**

1. Run `python -m pytest tests/test_idle_timeout.py -v` → all pass.
2. Sign in, leave the tab idle past 300 s → observe the countdown and redirect to `/login?reason=expired`.
3. Inspect `frontend/src/lib/session.js` and `ValidationSettings.jsx` for an interval control → none exists.
4. Record ST-002 as **Partial**: timeout works; the interval is environment-controlled only.

##### Test Case `ST-003` — Dashboard aggregates

| Field | Details |
|---|---|
| Description | Verify the landing page returns the org-scoped counts and recent activity in one call, quickly. |
| Requirements tested | REQ-004, REQ-010; NB-002 |
| Preconditions | Demo dataset loaded |
| Inputs / test data | Admin token |
| Tools / environment | `curl`, browser |
| Expected result | `GET /api/dashboard` 200 in well under 5 s with counts, trend, recent orders/shipments, low stock, open tickets; values are plausible for the seed |
| Pass/fail criteria | 200, complete key set, response < 1 s |

**Procedure:**

1. `GET /api/dashboard` with the admin token → record status and elapsed time.
2. Confirm the payload contains the count block, trend series, recent orders, recent shipments, low-stock list and open tickets.
3. Open `/dashboard` in the browser and compare the KPI cards to the API values.

##### Test Case `ST-004` — Customer master, names, search and address freeze

| Field | Details |
|---|---|
| Description | Verify customer read/search, hyphenated names, wildcard search, and the GEN-030 refusal to change a shipping address once the customer has a shipment. |
| Requirements tested | REQ-005; ORD-002; GEN-013, GEN-014, GEN-030 |
| Preconditions | Demo customers; at least one customer with a shipment |
| Inputs / test data | `?search=*a*`, `?search=?a*`; a hyphenated customer; a shipped customer |
| Tools / environment | `curl`, browser |
| Expected result | List 200; wildcard returns filtered rows; names stored verbatim; PATCH of a shipped customer's shipping address → 409 |
| Pass/fail criteria | All four behaviors match; the error names the reason |

**Procedure:**

1. `GET /api/customers` → 200 with 32 seeded customers.
2. `GET /api/customers?search=*a*` and `?search=?a*` → each returns a subset consistent with the DEC-020 syntax.
3. Open a customer with a hyphenated name and confirm it is displayed verbatim.
4. Attempt to change a shipped customer's shipping address → expect 409; change the billing address → expect 200.

##### Test Case `ST-005` — Order entry: totals, availability, limits, shortage

| Field | Details |
|---|---|
| Description | Verify server-computed totals, the availability probe with available quantity and planned-receipt ETA, the $3,000/$500 limits, and the user-requested shortage ticket. |
| Requirements tested | REQ-006; ORD-001/005/006/008–012 |
| Preconditions | Inventory items with known availability; preferred, ok and shaky customers |
| Inputs / test data | A multi-line order; an over-limit order per status; an order above available stock |
| Tools / environment | `curl`, browser, pytest `test_orders.py` / `test_order_logic.py` |
| Expected result | Availability returns `sufficient`, `available_quantity`, `expected_date`; a client-supplied price/total is ignored; ok > $3,000 and shaky > $500 rejected with the limit; a shortage is 409 with available + ETA and the ticket action succeeds |
| Pass/fail criteria | All checks match; prices/totals recomputed server-side |

**Procedure:**

1. Run `python -m pytest tests/test_orders.py tests/test_order_logic.py -v` → all pass.
2. `POST /api/orders/availability` for a line above stock → 200/409 with `available_quantity` and `expected_date`.
3. In the browser, build a multi-line order; change a unit price in the request payload → the server ignores it and returns the computed total.
4. Attempt an ok-customer order over $3,000 and a shaky-customer order over $500 → each rejected naming the limit.
5. Trigger a shortage and use "Request a trouble ticket" → a linked ticket is returned.

##### Test Case `ST-006` — Inventory tracking, committed stock and dispositions

| Field | Details |
|---|---|
| Description | Verify inventory read by flavour/size, the availability split, removal with a disposition and the automatic defect/spoilage ticket, the disposition report, and whether committed stock is visible. |
| Requirements tested | REQ-007; INV-001–INV-010 |
| Preconditions | Demo inventory; one item with committed stock; one removable item |
| Inputs / test data | A defective/spoilage removal of 5 units; a month period |
| Tools / environment | `curl`, browser |
| Expected result | `GET /api/inventory` 200 with on-hand/committed/available; removal 200 with a linked ticket; report 200; **committed stock is not displayed in the UI** (expected failure) |
| Pass/fail criteria | Read/removal/report pass; committed-stock display fails; no item create/retire route exists |

**Procedure:**

1. `GET /api/inventory` → 24 items with `quantity_on_hand`, `quantity_committed`, `quantity_available`.
2. Open `/inventory` → confirm cards show available stock; confirm committed stock is **not** shown (record ST-006 Partial).
3. Run `pytest tests/test_inventory_disposition.py -v` → pass.
4. `POST /api/inventory/<id>/removals` with `defective` → 200 and a linked ticket number.
5. `GET /api/reports/inventory-disposition?period=month` → 200 with shipped/defective/spoilage totals.
6. Probe `POST /api/inventory` (item create) → 405/404; record the missing write surface (R-012).

##### Test Case `ST-007` — Shipment query, detail and status filtering

| Field | Details |
|---|---|
| Description | Verify shipment list/detail, SHP-007 filters, activity history, boxes, and the shipped-date filter that depends on `shipped_at`. |
| Requirements tested | REQ-008; SHP-001–SHP-007, NB-004 |
| Preconditions | Demo shipments in several statuses |
| Inputs / test data | `?status=in_transit`, `?city=...`, `?shipped_from=...` |
| Tools / environment | `curl`, browser |
| Expected result | List/detail 200; filters narrow correctly; activity history returned; the shipped-date filter returns no rows for API-created shipments because `shipped_at` is never written (expected failure) |
| Pass/fail criteria | Core query/detail pass; shipped-date filter fails |

**Procedure:**

1. `GET /api/shipments` → 200; `?status=in_transit` → a subset.
2. `GET /api/shipments/<id>` → boxes, events, loss/damage and destinations present.
3. `?shipped_from=<date>` → compare against the demo rows; identify whether `shipped_at` is populated.
4. Inspect `update_shipment`/`add_shipment_event` for a `shipped_at` write → none; record R-014.

##### Test Case `ST-008` — Loss/damage, ticket, reshipment and retention

| Field | Details |
|---|---|
| Description | Verify a lost/damaged record stores the box, problem, vendor and cost and opens a ticket; verify the retention trigger; check reshipment operability. |
| Requirements tested | REQ-008; SHP-008–SHP-011 |
| Preconditions | A shipment with a box; scratch database for the retention harness |
| Inputs / test data | Damage cost $100; delete attempts inside/outside the 30-day window |
| Tools / environment | `curl`, `verify_c1_schema.sh`, browser |
| Expected result | Loss/damage + ticket created and linked; deletes inside the window raise `ICE01` (409); a delete 40 days past the later milestone succeeds; the reshipment link exists but has no UI control (expected partial) |
| Pass/fail criteria | Loss/damage, ticket and retention pass; reshipment UI fails |

**Procedure:**

1. `POST /api/shipments/<id>/loss-damage` with a box, problem, vendor and cost → 200 with a ticket number.
2. Run `bash backend/db/verify/verify_c1_schema.sh` → IT-017 retention assertions pass.
3. Attempt `DELETE` on a retained shipment → 409 with SQLSTATE `ICE01`.
4. Inspect `/shipments/new` for a reshipment selector → none; record R-015.

##### Test Case `ST-009` — Trouble-ticket lifecycle and query

| Field | Details |
|---|---|
| Description | Verify internal and customer-facing ticket creation, the open → being worked → closed lifecycle, and query by customer, type, status, reported date and resolved date. |
| Requirements tested | REQ-009; TKT-001–TKT-009 |
| Preconditions | Demo tickets; a customer and an admin |
| Inputs / test data | Internal ticket, customer ticket, status changes, each filter |
| Tools / environment | `curl`, browser |
| Expected result | 200 on create/list/detail; customer reporter is distinct from the operator; status/resolution/date persist; every filter narrows correctly |
| Pass/fail criteria | All fields and filters match |

**Procedure:**

1. `GET /api/trouble-tickets` → 73 seeded tickets.
2. Apply each filter (`customer`, `problem_type`, `status`, `reported_from/to`, `resolved_from/to`) → each returns a consistent subset.
3. Create an internal and a customer-facing ticket; confirm the reporter differs.
4. Move a ticket open → being worked → closed with a resolution; confirm the resolved date is set.

##### Test Case `ST-010` — Ticket reports and CSV export

| Field | Details |
|---|---|
| Description | Verify the open-ticket summary, the period problems report, the daily status averages and the Excel-importable export. |
| Requirements tested | REQ-009; TKT-010–TKT-013 |
| Preconditions | Demo tickets with status history |
| Inputs / test data | `period=month/year`; export filters |
| Tools / environment | `curl`, spreadsheet reader |
| Expected result | Three report endpoints 200; averages present; CSV 200 with UTF-8 BOM, CRLF, formula-injection guard; the open summary lacks date-reported/date-closed grouping (expected partial) |
| Pass/fail criteria | Reports and export pass; grouping clause fails |

**Procedure:**

1. `GET /api/reports/tickets/open-summary` → 200 with priority/type groups.
2. `GET /api/reports/tickets/problems?period=month` → 200 with reported count and average days to close.
3. `GET /api/reports/tickets/daily-status` → 200 with average open and being-worked per day.
4. Download `export.csv` and open it in a spreadsheet → columns parse; inspect the BOM and header.
5. Confirm no `group_by` option exists for reported/closed dates; record R-020.

##### Test Case `ST-011` — Invitations, roles and account administration

| Field | Details |
|---|---|
| Description | Verify admin-only invitation creation/listing, member 403, and the presence/absence of account administration. |
| Requirements tested | REQ-001, REQ-003, REQ-010; GEN-005 |
| Preconditions | Admin and member accounts |
| Inputs / test data | A new email + role; a member token |
| Tools / environment | `curl`, browser |
| Expected result | Admin create/list 200; member 403; invitation acceptance creates the account with the invited role/org; deactivate/role-change controls are absent (expected partial for REQ-010) |
| Pass/fail criteria | Invitation flow passes; account administration fails |

**Procedure:**

1. As admin, `POST /api/invitations` → 200 with a one-time link; `GET /api/invitations` → the pending row.
2. As member, repeat the POST → 403.
3. Accept the invitation in a private browser window → account created with the invited role/org; the token cannot be reused.
4. Inspect the Invitations/Account pages for deactivate or role-change controls → none; record REQ-010 Partial.

##### Test Case `ST-012` — Help, value lists and validation settings

| Field | Details |
| --- | --- |
| Description | Verify screen help, field help, admin editing of help text, the F4 value list, and the maintained validation parameters. |
| Requirements tested | REQ-011; GEN-011, GEN-012, GEN-019–GEN-022 |
| Preconditions | Admin and member signed in; demo content |
| Inputs / test data | Help key `dashboard`; value list `customer_status`; limit settings |
| Tools / environment | `curl`, browser |
| Expected result | `GET /api/help` 200; member `PUT` help 403; admin edit saved and re-read; F4 opens `customer_status`; validation settings 200 and admin-only update; help is absent on several screens (expected partial) |
| Pass/fail criteria | Mechanisms pass; universal coverage fails |

**Procedure:**

1. `GET /api/help?keys=dashboard` → 200 with default or override text.
2. As member, `PUT /api/help/dashboard` → 403; as admin → 200; re-read shows the edit.
3. Open a customer form, place the cursor in State and press F4/Alt+↓ → the maintained value list opens.
4. `GET /api/settings/validation` → 200 with limits/terms; confirm admin-only update.
5. Open Dashboard/Inventory/Shipments → confirm screen help is missing; record R-017.

##### Test Case `ST-013` — Print and preview

| Field | Details |
| --- | --- |
| Description | Verify print/preview with headers and filters hidden on paper, whole or as a filtered subset. |
| Requirements tested | REQ-011; GEN-017, GEN-018 |
| Preconditions | Signed in; representative list/report pages |
| Inputs / test data | Customers, Orders, Outstanding Invoices, Shipment Reports, Ticket query |
| Tools / environment | Browser print preview |
| Expected result | Each page prints with an ICE TRACK header, no filter/button chrome; reports print whole or filtered; several other screens have no print control (expected partial) |
| Pass/fail criteria | Covered screens pass; "any display" fails |

**Procedure:**

1. Open each covered page and choose Print / Preview → confirm the header block and hidden controls.
2. Apply a report filter, then print → the filtered subset prints.
3. Open Inventory, Dashboard, Shipments list and Settings → confirm no print control; record R-017.

##### Test Case `ST-014` — Schema migration, rollback and concurrency

| Field | Details |
|---|---|
| Description | Verify that the migration chain applies, each rollback restores the prior shape, and two concurrent reservations cannot oversell. |
| Requirements tested | REQ-006, REQ-008, REQ-011; ORD-010 |
| Preconditions | Docker `db` running; scratch database allowed |
| Inputs / test data | 10 units on hand; two 7-unit reservations |
| Tools / environment | `verify_c1_schema.sh`, `test_c3_concurrency.py` |
| Expected result | Migration applies; assertions pass; rollback restores; re-apply passes; exactly one reservation succeeds and committed = 7 / available = 3 |
| Pass/fail criteria | All assertions pass |

**Procedure:**

1. `bash backend/db/verify/verify_c1_schema.sh` → all assertions pass, scratch DB dropped.
2. `TEST_DATABASE_URL=... python -m pytest tests/test_c3_concurrency.py -v` → exactly one reservation succeeds.
3. Run the full offline suite: `python -m pytest tests/ -q` → 455 passed, 7 skipped.

##### Test Case `ST-015` — Transaction labelling

| Field | Details |
|---|---|
| Description | Inspect whether required transactions carry the acting user and date/time. |
| Requirements tested | GEN-006 |
| Preconditions | Demo data with inventory movements, orders, shipments, tickets |
| Inputs / test data | `inventory_movements`, `orders`, `shipments`, `trouble_tickets`, `shipment_events`, `ticket_status_history` |
| Tools / environment | SQL via `docker compose exec db psql` |
| Expected result | Actor/time present on inventory movements, orders, shipments, tickets and payments; missing on `order_items`, `shipment_box_items` and `ticket_status_history` (expected partial) |
| Pass/fail criteria | Core records pass; all-transaction coverage fails |

**Procedure:**

1. Query each table for its actor and timestamp columns.
2. Record which tables lack an actor column.
3. Record GEN-006 as Partial; link R-020.

#### Test Procedure Review / Inspection Notes *(Optional)*

- The procedure set was reviewed on 12/03/26 against the 85 requirement IDs. Three cases were added after review (ST-002 interval configurability, ST-006 committed-stock display, ST-007 shipped-date filter) because the first draft would have silently passed partial requirements.
- Every mutating step that could alter the demo dataset was replaced with a read-only probe or a rejection path; the only writes are to throwaway scratch databases and to records the test explicitly creates and does not rely on afterward.
- Date-sensitive cases use the seeded six-month window; a future tester should run them within the same window or re-seed with `make demo`.

### 10.c. Test Tool Development *(If Applicable)*

#### Test Tool Design

- **Tool name:** ICE TRACK Schema Verification Harness — `backend/db/verify/verify_c1_schema.sh`
- **Purpose:** Prove that a schema migration applies cleanly on top of the baseline, that the structures the class requirements need actually exist and behave, and that the paired rollback restores the previous schema — without touching the development database and without a Postgres client or a database on the host.
- **Design:** A shell driver plus two SQL assertion files. The driver creates a throwaway database inside the existing Compose `db` container (`ice_track_c1_test`), applies `backend/db/init/*.sql` in order, runs `c1_assertions.sql`, applies the rollback from `backend/db/down/`, runs `c1_rollback_assertions.sql`, then re-applies the forward migration and re-runs the assertions to prove the round trip. The assertions are plain `DO` blocks that `raise exception` with the acceptance criterion named in the message, so a failure is self-describing and the files also run by hand under `psql` with no framework. The script refuses to drop any database whose name does not match `^ice_track_.*_test$`.
- **Inputs/outputs:** Input — the SQL files under `backend/db/init/` and `backend/db/down/`, plus the two assertion files under `backend/db/verify/`. Output — a pass/fail line per acceptance criterion and a non-zero exit on the first failure; the scratch database is always dropped on exit.
- **Implementation environment:** Docker Compose (`postgres:17-alpine`). Every script is piped into the container's `psql` over stdin with `ON_ERROR_STOP=1`, so no host `psql` is needed. The same assertions are reachable from pytest via `backend/tests/test_c1_schema.py`, skipped unless `TEST_DATABASE_URL` points at a throwaway database.

#### Test Tool Design Review / Inspection Notes *(Optional)*

- Designed during ticket C1 (12/02/26) after the requirements audit found no way to verify a schema migration at all: the pytest suite is fully offline by design and the repository had no test database, no SQL test harness and no CI. Kept deliberately dependency-free — shell and SQL only — so a reviewer can run it on a machine with just Docker installed.
- Design decision worth recording: the tool creates its own scratch database rather than running against the development one, so the check is safe to run at any time and cannot destroy dev data.
- Design decision worth recording: the down-migration lives in `backend/db/down/`, outside the directory the Postgres image executes automatically, so a rollback can never be applied by accident on a fresh volume.

#### Test Tool Testing Results

| Tool test ID | Objective | Expected result | Actual result | Pass/fail | Notes |
|---|---|---|---|---|---|
| TT-001 | The harness detects real defects rather than passing silently | A defect in the migration surfaces as a named assertion failure and a non-zero exit | Two genuine defects were caught this way during development and fixed before the ticket closed: an opening balance written directly to `inventory_items.quantity_on_hand` left the ledger and the counter disagreeing, and the deactivation check was written in the direction "inactive implies a deactivation timestamp", which made the rollback-then-re-apply round trip fail | Pass | — |
| TT-002 | The harness never touches the development database | Only the scratch database is created, used and dropped | Confirmed — the script connects only to `ice_track_c1_test` and refuses to drop any name that does not match `^ice_track_.*_test$`; the trap drops it on exit whether the run passed or failed | Pass | — |
| TT-003 | The harness runs without a Postgres client on the host | The check completes on a machine with only Docker installed | Confirmed — scripts are piped into the container's `psql` over stdin; the host has no `psql` installed and the run still passed | Pass | — |

### 10.d. Test Results Report

> [!important] Provenance
> The course template asks for 10.d from the team that independently tested the system. **No independent tester's report was received or exists in the repository.** This section therefore records the team's own final system-test execution against the delivered build, with live evidence, and marks every result as team-executed. If an independent report arrives, append it here without altering 10.a–10.c. This limitation is tracked as R-021.

#### Execution Summary (12/03/26)

| Check | Command / method | Result |
| --- | --- | --- |
| Backend unit/integration suite | `python -m pytest tests/ -q` | **455 passed, 7 skipped** (2.27 s); the 7 skips are real-Postgres modules gated on `TEST_DATABASE_URL` |
| Frontend unit suite | `npm test` (vitest) | **39 passed** across 8 files |
| Static analysis | `npm run lint` | Clean (0 errors, 0 warnings) |
| Production build | `npm run build` | Succeeded; one chunk-size advisory (530 kB) |
| Live API smoke | `curl`/`urllib` against `192.168.64.2:5000` with the demo dataset | 17 read/report endpoints 200 in **11–54 ms**; health 4 ms |
| Negative paths | No token / bad password / member admin op / reused token | 401 / 401 / 403 / 401 |
| Schema harness | `verify_c1_schema.sh` (IT-007–IT-019) | Pass (previously executed; not re-run today) |
| Concurrency | `test_c3_concurrency.py` (IT-020) | Pass (previously executed) |

#### Executed System Tests

| Test ID | Requirement(s) | Execution date | Tester | Build/version | Result | Defect/risk ID | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ST-001 | REQ-002, REQ-003; GEN-004/005/007 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | Health 200; tokenless 401; bad password 401; admin login 200; member admin-op 403; member read 200; logout 204 then token 401 |
| ST-002 | REQ-002; GEN-007/008 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-018 | Timeout, redirect and server enforcement pass; the interval is env-controlled only — no user-facing control |
| ST-003 | REQ-004, REQ-010; NB-002 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | `GET /api/dashboard` 200 in 46 ms; all seven response groups present and consistent with the seed |
| ST-004 | REQ-005; ORD-002; GEN-013/014/030 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | 32 customers; `*`/`?` filters return consistent subsets; hyphenated names verbatim; shipped-address PATCH 409 (UT-066) |
| ST-005 | REQ-006; ORD-001/005/006/008–012 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | Server totals/limits verified by the order test modules (`test_orders.py`, `test_order_logic.py`); availability returns available + ETA; shortage ticket path verified by IT-026 |
| ST-006 | REQ-007; INV-001–INV-010 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-012, R-013 | 24 items read; removal → disposition + ticket and the disposition report pass; committed stock is not displayed; item create/retire and planned-receipt routes absent |
| ST-007 | REQ-008; SHP-001–SHP-007 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-014 | List/detail/status/city filters pass (218 shipments); `shipped_at` is never written, so the shipped-date filter matches nothing |
| ST-008 | REQ-008; SHP-008–SHP-011 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-015 | Loss/damage + linked ticket pass (IT-028); retention passes (IT-017); reshipment has no UI control |
| ST-009 | REQ-009; TKT-001–TKT-009 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | 73 tickets; all six filters consistent; internal vs. customer reporter and lifecycle pass (IT-021–IT-024) |
| ST-010 | REQ-009; TKT-010–TKT-013 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-020 | Three reports and the BOM/CRLF CSV pass; no grouping by date reported / date closed |
| ST-011 | REQ-001, REQ-003, REQ-010; GEN-005 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | REQ-010 partial — risk not yet recorded | Invitation flow and member 403 pass (UT-016–UT-023); no deactivate/role-change account administration |
| ST-012 | REQ-011; GEN-011/012/019–022 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-017 | Help GET/edit, F4 value list and validation settings pass; no screen help on several screens; field help is partial |
| ST-013 | REQ-011; GEN-017/018 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-017 | Print/preview with headers and filtered subsets passes on the covered screens; not every display has a print control |
| ST-014 | REQ-006, REQ-008, REQ-011; ORD-010 | 12/03/26 | Aaron (team) | `03eb5ec` | **Pass** | — | Migration/rollback harness and the two-thread reservation test pass; full suite 455/7 |
| ST-015 | GEN-006 | 12/03/26 | Aaron (team) | `03eb5ec` | **Partial (expected fail)** | R-020 | Actor/time on inventory movements, orders, shipments, tickets, payments; missing on `order_items`, `shipment_box_items`, `ticket_status_history` |

**Totals:** 6 Pass, 9 Partial (each with a named, expected clause failure), 0 unrecorded Fail. Two Severity 1 records remain open (R-012 inventory write surface, R-014 shipment lifecycle), plus R-021 as a deliverable risk (independent-test provenance); none blocks login, ordering, or data integrity for the delivered demo. The partials are recorded as risks rather than hidden.

#### Defect Discovery Profile

The project did not use a separate defect tracker; defects and requirement gaps were recorded in the §9 risk register. The profile below uses those records. Severity: 1 = data exposure or core workflow unusable; 2 = requirement divergence or deliverable risk; 3 = functional gap with a workaround; 4 = cosmetic/configuration.

| Reporting period | New defects | Severity 1 | Severity 2 | Severity 3 | Severity 4 | Cumulative defects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 09/10–10/29 (initiation) | 3 | 0 | 1 | 1 | 1 | 3 |
| 10/30–11/21 (audit/decisions) | 5 | 1 | 1 | 3 | 0 | 8 |
| 11/22–11/30 (foundations) | 3 | 0 | 0 | 2 | 1 | 11 |
| 12/01–12/03 (modules/final) | 10 | 2 | 1 | 5 | 2 | 21 |

#### Defect Closure Profile

| Reporting period | Defects opened | Defects closed | Remaining open | Reopened | Average closure time |
| --- | ---: | ---: | ---: | ---: | --- |
| 09/10–10/29 | 3 | 0 | 3 | 0 | — |
| 10/30–11/21 | 5 | 0 | 8 | 0 | — |
| 11/22–11/30 | 3 | 0 | 11 | 0 | — |
| 12/01–12/03 | 10 | 10 | 11 | 0 | Same sprint for all 10 (recorded and closed within 11/21–12/03) |

**Closure notes:** R-001–R-010 are closed or resolved (10 of 21). The 11 open records are R-011 (accepted interpretation risk) and R-012–R-021 (final-audit gaps); none blocks the delivered milestone. Average closure time is reported qualitatively because discovery dates for the earliest records were not instrumented before the 11/21 audit; every closed record was resolved within one sprint of being recorded in the risk register. No defect was reopened.

#### Notes and Limitations

- The demo dataset is deliberately small in some dimensions (24 inventory items, 32 customers, 73 tickets); counts verify wiring, not scale. Load behavior is unmeasured (R-019).
- The 7 skipped pytest modules require `TEST_DATABASE_URL`; they were executed separately in the migration harness and concurrency test, which is why ST-014 still passes.
- Live checks ran against the Docker stack on the LAN address; `127.0.0.1:5000` is claimed by macOS AirPlay on the development host. This is an environment note, not an application defect.
- Results are from a single tester on one machine. Cross-browser, Windows, and multi-user concurrent-UI testing were not performed.

---

## 11. Team Timesheets

> [!warning] Living Section
> Update this section in every deliverable.


### 11.a. Project Timesheet

### 11.b. Activity Log

| Date | Team member | WBS ID / task | Activity description | Hours | Deliverable / evidence |
|---|---|---|---|---:|---|
| 09/10 | Aaron / All members | 1.1 | Discussed project scope, user flow, technology stack, and team assignments | 1 | Meeting notes — 9.10 |
| 09/15 | Aaron / All members | 1.3 | Reviewed React/Flask setup, GitHub Workspace, database, dashboard, and Sprint 1 | 1 | Meeting notes — 9.15 |
| 09/16 | Nico | 1.3 | Set up the Flask backend with Supabase client integration (initial `app.py`) | 2 | GitHub commit `0e00dc4` — `backend/app.py` |
| 09/17 | Aaron / All members | 1.3 | Confirmed technology decisions, Sprint 1 tasks, and team responsibilities | 1 | Meeting notes — 9.17 |
| 09/22 | Matthew | 1.2 | Designed rough sketches of the main application pages and dashboard layout | 1 | GitHub commit `b01b0dc` — `ui-sketches/*.jpg` |
| 09/22 | Patricia | 1.7 | Developed additional test cases and matched them to requirements | 1 | Test-case document/code |
| 09/22 | Alex | 1.6 | Worked on activity-log and shipment-tracking requirements | 1 | Activity-log/shipment design |
| 09/22 | Aaron | 1.3 | Worked on Docker setup | 1 | GitHub Dockerfiles |
| 09/24 | Nico | 1.3 | Researched Supabase and database requirements | 1 | Database research/schema |
| 09/24 | Tony | 1.3 | Worked on the React and Flask application setup | 1 | GitHub repository/application setup |
| 09/23–10/20 | Patricia | 1.7 | Test case development and requirements coverage — hours reported in the team timesheet; activity not itemized individually | 2 | Test-case document/code |
| 10/21 | Tony | 1.4 | Cleaned up project setup/README and added the initial login page | 2 | GitHub commit `075b11a` — `Login.jsx`, `app.py`, `README.md` |
| 10/24 | Tony | 1.4 | Connected the login flow to Supabase authentication (frontend ↔ Flask ↔ GoTrue) | 2 | GitHub commit `c296296` — `app.py`, `Login.jsx` |
| 10/25 | Tony | 1.3 | Authored the initial Supabase database schema: 8 tables, 5 enums, triggers, indexes, and RLS | 3 | GitHub commit `491aada` — `supabase/migrations/20261024000000_initial_schema.sql`, `config.toml` |
| 10/27 | Alex | 1.6 | First draft of the shipment tracking page: navbar, order cards, status styling | 3 | GitHub commit `1744678` — `ShipmentTracking.jsx`/`.css` |
| 10/28 | Patricia | 1.7 | Added planned unit tests to the test plan: logout, session handling, role checks, invitations, customers, orders (UT-012–UT-032) | 2 | GitHub commit `0cf6f9c` — `Project_Notebook.md` §8.b |
| 10/28 | Aaron | 1.4 | Restructured routes: public landing page at `/` plus protected shell for Dashboard, Customers, Orders, Inventory, Shipments, Trouble Tickets, and Account | 2 | GitHub commits — `App.jsx`, `AppLayout.jsx` |
| 10/28 | Aaron | 1.4 | Built the shadcn signup page and wired signup/login to the backend, persisting session tokens in localStorage | 2 | GitHub commits — `Signup.jsx`, `Login.jsx`, `auth.js` |
| 10/29 | Aaron | 1.4 | Integrated Supabase auth in Flask: pre-confirmed admin signup (no email verification) with session serialization and login error mapping | 2 | GitHub commits — `app.py`, `.env.example` |
| 10/29 | Aaron | 1.7 | Added and ran pytest coverage for the signup and login endpoints (32 tests passing) | 1 | `backend/tests/` — signup/login test cases |
| 10/29 | Nico | 1.2 | Designed the UML Component Architecture diagram illustrating the application's major components, interfaces, and relationships | 1 | UML Component Architecture diagram |
| 10/29 | Patricia | 1.7 | Corrected her entry in the project timesheet and continued test-plan work against the §8.b coverage rows — hours reported in the team timesheet | 2 | GitHub commit `59b7e41` — `Project_Notebook.md` §11, §8.b |
| 11/28 | Aaron | 1.4 | Implemented ticket A1 — enforced server-side authentication on the data endpoints (`login_required` Bearer-token checks), fixed the `/api/inventory` table-name mismatch, and restricted CORS to a configurable origin allowlist | 1 | GitHub PR #22 — `backend/app.py`, `backend/tests/test_inventory.py` |
| 11/28 | Aaron | 1.1 | Implemented ticket D1 — recorded the project decisions: the org-based permission matrix (DEC-002), the invitation flow (DEC-003), and the five-minute idle timeout (DEC-004) | 1 | GitHub PR #23 — `meeting-notes/DECISIONS.md` |
| 12/01 | Aaron | 1.3 / 1.4 | Migrated the backend off Supabase onto locally-hosted Postgres (self-managed bcrypt auth, session tokens, psycopg data layer, Docker Compose db service, schema port, test-suite rewrite, PRs #24/#25) and implemented the A2 session lifecycle (idle timeout, server-side logout, cross-tab sync, countdown badge); updated README, CLAUDE.md, DECISIONS.md, and this notebook | 3 | GitHub commits `1d7dde1`, `fc4d421`, `4abe807`, `3199cc2` — PRs #24, #25 |
| 12/01 | Aaron | 1.4 | Implemented ticket B1 — role-based access control: org-based DEC-002 revision (organizations/invitations tables, org_id tenancy), per-request profile checks in `login_required` with deny-by-default 403s, `require_role` decorator, invitation flow replacing signup (410, hashed single-use tokens, accept endpoint, dev seed), frontend role-aware UI (`/accept-invite`, admin Invitations page, hidden nav), and the RBAC/invitation pytest coverage (71 passing); verified end-to-end in Docker; updated CLAUDE.md, DECISIONS.md, README, and this notebook | 3 | GitHub — PR (B1: feature/b1-rbac-orgs) |
| 12/02 | Aaron | 1.5 | Implemented ticket C1 — schema expansion: customer status and separate shipping/billing addresses, admin-maintained flavor and container-size reference lists, available-vs-committed stock, the append-only inventory movement ledger with dispositions, and the planned-receipts schedule; established the forward-migration/rollback convention, built the DB-backed migration verification harness, and recorded the model in DEC-018/019 and §7.b | 2 | GitHub PR #31 — `backend/db/init/02_20261202_c1_schema_expansion.sql`, `backend/db/down/`, `backend/db/verify/` |
| 12/02 | Aaron | 1.5 | Implemented ticket C2 — Customers module end-to-end: org-scoped CRUD API (`/api/customers` list/detail/create/update/delete) with admin-only writes, nested shipping/billing addresses, required-field + status/email validation, and DEC-020 wildcard search (`*`/`?` → bound ILIKE across name/email/phone); wired the existing mock Customers/New/Detail pages to the API with member-safe controls, removed the placeholder data module, added the status help text, and added pytest coverage (UT-024–UT-029; 105 passed offline); recorded DEC-020 and updated this notebook | 5 | GitHub PR #32 — `backend/app.py`, `backend/tests/test_customers*.py`, `frontend/src/lib/customers-api.js`, `frontend/src/pages/Customer*.jsx` |
| 12/02 | Aaron | 1.5 / 1.6 | Implemented ticket C4 — Shipment tracking (estimated 4–6 h): the schema migration (regions, the org-scoped shipping catalogue, boxes, loss/damage, reshipment, the destination snapshot and the retention trigger) with its rollback and DB-backed verification harness; the org-scoped shipment API with its SHP-007 filters, boxes, activity history, the lost/damage record and its trouble ticket, the shipping options, the three shipment-status reports and the GEN-030 address freeze; the wired shipment pages, the shipment reports and the admin shipping settings; 218 pytest cases pass offline; recorded DEC-021/DEC-022 and updated this notebook; opened issue #34 for the two criteria C3 must complete | 5 | GitHub PR #33 — `backend/db/init/03_20261202_c4_shipments.sql`, `backend/app.py`, `backend/shipment_logic.py`, `frontend/src/pages/Shipment*.jsx` |
| 12/02 | Aaron | 1.5 | Implemented ticket C3 — Order entry (estimated 3–5 h): the `04` schema migration (order dates, shipping type, server totals, payment columns, `inventory_reservations`, `order_payments`) with its rollback and verification harness; the order API (create with server-side totals and atomic reservation, list/detail, modify, cancel, payments, availability, shortage ticket) with the ORD-012 status limits, GEN-028 customer gate, ORD-014 post-shipment billing and ORD-015 payment sync; the C4 handoff (shipments consume reservations, `GET /api/orders` widened while keeping the shipment form's shape); the wired Orders list/new/detail pages; 291 pytest cases pass offline plus the real-Postgres concurrency test; recorded DEC-023 and updated this notebook | 4 | GitHub PR #36 — `backend/db/init/04_20261202_c3_orders.sql`, `backend/app.py`, `backend/order_logic.py`, `frontend/src/pages/Order*.jsx` |
| 12/02 | Nico | 1.8 / 1.6 | Completed Ticket #30 — database schema documentation and ER diagrams. Completed Ticket #19 (C5) — trouble ticket management, database migrations, ticket lifecycle, search and filtering, recommended actions, cross-module integration, and manual acceptance testing. | 6 | [Issue #30](https://github.com/aacayanan/cookies-n-cream/issues/30), [Issue #19](https://github.com/aacayanan/cookies-n-cream/issues/19) |
| 12/03 | Aaron | 1.6 | Made the trouble tickets query page printable (TKT-009): print-friendly layout and button, with the screen help updated to match | 1 | GitHub PR #41 — `frontend/src/pages/TroubleTickets.jsx` |
| 12/03 | Aaron | 1.4 | Wired the dashboard to real org-scoped data: the `GET /api/dashboard` aggregation (counts, recent orders and shipments, low stock, open tickets) with its pure logic module, replacing the mock data module | 1 | GitHub PR #42 — `backend/dashboard_logic.py`, `frontend/src/pages/Dashboard.jsx` |
| 12/03 | Aaron | 1.5 | Added flavor cards with size selection to the inventory page: the flavor catalogue API, the `image_key` migration and bundled flavor images, and the card layout | 1 | GitHub PR #44 — `backend/db/init/10_20261203_inventory_flavor_images.sql`, `frontend/src/pages/Inventory.jsx` |
| 12/03 | Aaron | 1.4 | Redesigned the dashboard: KPI stat cards, a 7/30/90-day order/revenue trend chart (SVG, range and metric toggles, tooltip, data table), and a recent-orders table carrying quantity, payment status, and ship-by metadata | 1 | GitHub PR #46 — `frontend/src/components/TrendChart.jsx`, `frontend/src/pages/Dashboard.jsx`, `backend/dashboard_logic.py` |
| 12/03 | Nico | 1.7 / 1.8 | Updated Ticket #30 database documentation and current ER diagram to reflect all ten SQL migrations, including 32 tables and 81 foreign-key relationships. Updated the Project Notebook with manual integration test cases IT-021–IT-029 in Section 8.e (Integration Test Plan) and Section 8.g (Integration Test / Retest Results). Updated REQ-009 to Implemented in Section 6.b (Requirements Analysis). | 2 | `docs/database/schema-overview.md`, `docs/database/erDiagramCurrent.png`, `meeting-notes/Project_Notebook.md` |
| 12/03 | Matthew | 1.2 | Completed ticket #27 draft customer maintenance wireframes and interaction states. .md document containing schemas for customer list and name search, create and edit customer, including shipping and billing addresses and customer status, required-field validation and save/cancel behavior, loading, empty, search-no-results, validation-error, and server-error states, keyboard/focus order and any accessibility concerns noticed, as well as documentation about assumptions and questions held for implementation. | 5 | `docs/design/customer-maintenance.md` |
| 12/03 | Marco (Tony) | 1.5 / 1.6 / 1.7 | Implemented ticket C6 — print/preview with report headers (GEN-017/018), contextual screen and field help with admin editing (GEN-019–022), user-maintained value lists (GEN-012) and validation settings (GEN-011), the outstanding-invoices, inventory-disposition and shipment-status report surfaces, ticket reports with status history (TKT-010–012) and the Excel-importable CSV export (TKT-013); the 7 h is apportioned 3 h to 1.5 and 4 h to 1.6 in §5 | 7 | GitHub PRs #39, #40 — `frontend/src/components/{PrintButton,ScreenHelp,HelpEditor,ValueListInput}.jsx`, `frontend/src/pages/{Reports,OutstandingInvoices,InventoryDisposition,TicketReports,ValidationSettings}.jsx`, `backend/db/init/06–09_*.sql` |
| **Total** | | | | **83** | |

### 11.c. Hours by Team Member

The table is reconciled from the itemized activity log above. **Cumulative** is the sum of every row for that member, including the one C6 row recorded from Marco's previously reported current-period total (7 h); "Tony" entries in the log are Marco Munoz (the Git author `antonio` / `mmunoz4538`). **Current period** covers 12/01–12/03. The earlier version of this table did not reconcile with the log (it reported 58 current / 71 cumulative) and is superseded.

| Team member | Current period (12/01–12/03) | Cumulative hours |
|---|---:|---:|
| Aaron Cayanan | 26 | 37.5 |
| Nicolaus Reyasbautista | 8 | 12 |
| Marco Munoz (Tony) | 7 | 15 |
| Patricia Alfonso | 0 | 7 |
| Matthew Guiao | 5 | 6 |
| Alex Ivaniuk | 0 | 4 |
| All members (team meetings 9/10, 9/15, 9/17) | 0 | 1.5 |
| **Total** | **46** | **83** |

**Reconciliation:** 83 itemized hours = the activity log's 76 h before the C6 row + 7 h for C6. Section 5 apportions the 7 h across WBS 1.5 (3 h) and 1.6 (4 h). Every member's cumulative figure now equals the sum of their own activity rows; the all-members meeting hours are carried separately rather than assigned to one person. The final total is well below the 280-hour estimate because the team's log records only time explicitly reported in meetings and commits; it is a lower bound, not a full effort accounting.


---

## 12. Lessons Learned

### 12.a. Comparison of Project Plans to Actual Performance

Section 4.b holds the measured comparison; this section explains it. The project delivered a working end-to-end system for all four client functional areas, but it did so in roughly twice the planned calendar time and at 2.5× the estimated production code size (3.1× counting tests), with less than a third of the estimated hours formally recorded.

| Dimension | Planned | Actual | Variance | Root cause |
| --- | --- | --- | --- | --- |
| Scope | 11 notebook REQs; a first increment of auth, dashboard, customers, orders | 85 class requirement IDs traced; all four modules plus reports/help/print; 44 Met, 41 Partial, 0 Missing | Scope grew 7.7× in requirement count | The initial notebook tracked a subset of the client document. The full transcription happened on 11/21, four weeks before delivery, and drove the C1–C6 ticket set. |
| Schedule | Six weeks (WBS 1.1–1.8) | ~12 weeks (09/10–12/03) | +6 weeks | A mid-project platform migration (Supabase → local Postgres, DEC-005) invalidated auth and data work; the security foundation (A1/A2/B1) and decision round (D1) were not in the original WBS; module integration concentrated in the final two weeks. |
| Size | 8,000 production LOC (8,900 with tests) | 20,209 production LOC (27,816 with tests) | +153% production (+212% with tests) | The estimate omitted the C1/C3/C4/C5 migrations, the C6 report/help/print surface, and the fully wired 25-page SPA. Frontend alone is 11,629 LOC vs. a 2,600 estimate. |
| Labor | 280 h | 83 h itemized | −70% | The log records only hours explicitly reported in meetings/commits; the size and schedule overruns show the estimate was low, not that effort was low. Time was not tracked weekly, so actual effort is understated. |
| Quality | Defects fixed before delivery; tests planned per endpoint | 455 backend + 39 frontend tests; 10 risks closed, 11 open; 0 missing requirements | Strong automated coverage; 11 documented gaps | The offline test seam made comprehensive testing cheap. Deferring system-level write-path tests let three gaps (shipment timestamps, inventory writes, ready-to-ship) survive until the final audit. |
| Process | JAD/prototype-driven | Decision log (DEC-002–DEC-023), 50 merged PRs, feature branches, PR review | Adapted, not abandoned | Formal JAD minutes were not recorded; the decision log and PR workflow served the same alignment purpose and left a better audit trail. |
| Team | Six members across WBS roles | Uneven: one member authored most integration work; others contributed modules, design, docs and tests | Bus-factor risk | Work was organized by ticket rather than by a balanced module ownership plan; availability varied. |

**Milestone comparison:**

| Milestone | Planned | Actual | Result |
| --- | --- | --- | --- |
| Requirements/plan notebook | 10/29 | 10/29 | Met |
| Authentication + roles (B1) | Week 2 (~9/23) | 12/01 | +10 weeks |
| Customers + orders (C2/C3) | Week 3 (~9/30) | 12/02 | +9 weeks |
| Shipments + tickets (C4/C5) | Week 4 (~10/07) | 12/02–12/03 | +8 weeks |
| Reports/help/print (C6) | Week 5 (~10/14) | 12/03 | +7 weeks |
| Final notebook/demo | Week 6 (~10/21) | 12/03 | +6 weeks |

### 12.b. Project Lessons Learned

**Requirements and scope**
1. **Transcribe the client's document at kickoff, not halfway through.** The team tracked 11 requirements for six weeks while the client document contained 85 auditable ones. The 11/21 audit changed the backlog overnight and added the C1–C6 tickets that defined the final month. The earlier the gap is visible, the cheaper it is.
2. **Separate "shall" from "should".** Treating every client sentence as equally mandatory made it hard to sequence work. The audit's modality column let the team prioritize the mandatory paths (auth, reservations, tickets) over polish (printing every screen).

**Architecture and platform**
3. **Choose a platform you can run and test locally.** The Supabase dependency cost a mid-project reset (DEC-005); the replacement — local Postgres plus self-managed auth — is simpler, fully testable offline, and removed an external failure mode. The migration was still expensive because it happened after auth and schema work existed.
4. **A thin, mockable data seam pays for itself.** `db.query`/`db.transaction` plus the `fake_db` router let 455 backend tests run in ~2.3 s with no database. That speed is why the suite grew to cover almost every endpoint. The one weakness was fixture design: pre-populating `shipped_at`/`delivered_at` hid the fact that the API never writes them.
5. **Extract modules before they grow.** `ticket_routes.py` is a clean, testable Blueprint; the other ~4,800 lines of routes stayed in one `app.py`. The modularity requirement (GEN-015) is defensible at the layer level but weaker at the module level.

**Process and decisions**
6. **A written decision log prevents re-litigation.** DEC-002–DEC-023 captured interpretations (tenancy, invitations, timeout, shipment model, order lifecycle) with dates and rationale. It made interim decisions safe to ship and gave this notebook a traceable basis. It is the practice most worth carrying forward.
7. **Small, ticket-scoped PRs integrate better than large late ones.** The 50-PR history is clean, but C3 had to merge C4 mid-flight, and late integration caused conflicts. Landing shared foundations (schema, auth, UI primitives) before dependent modules would have reduced this.
8. **Estimate and track in the same units.** The 8,900-LOC estimate was never reconciled until the end, and hours were logged sporadically. As a result the estimate could not guide decisions and the final variance is only partly explainable.

**Testing and quality**
9. **System tests find what unit tests structurally cannot.** One afternoon of live endpoint testing found the missing shipment timestamps, the dead ready-to-ship report, and the inventory write-surface gap — none of which the 455 unit tests could see because they mock or pre-seed the data. Budget an end-to-end pass per increment, not only at the end.
10. **Test the write path, not just the read shape.** Serializers and fixtures made the shipment API look complete. Asserting the database after a transition would have caught the same defect at C4 time.

**Design and delivery**
11. **Build cross-cutting UI primitives first.** Print, help, value lists and standardized messages were deferred to C6 and then had to be retrofitted into every screen; coverage is still partial. A shared `PrintButton`/`ScreenHelp`/message component at the first module screen would have made "every screen" the default.
12. **Reconcile the notebook continuously.** Statuses, tables and hours drifted from the code; the final reconciliation took significant effort and exposed inconsistencies (misaligned requirement rows, non-reconciling totals, stale risk dispositions). Updating the notebook in the same PR as the code would have prevented this.

**Teamwork**
13. **Balance ownership.** One member carried most integration and several members had little recorded activity. Ticket-based assignment delivered the system but created a bus factor. A named owner per module, with a secondary, would spread knowledge and load.

### 12.c. Lessons Learned Assessment

The table assesses each lesson against the evidence available at delivery. "Validated" means a measured outcome supports it; "Supported" means the evidence is consistent but not isolated; "Hypothesis" means it is a reasonable inference that the next increment should test.

| # | Lesson | Evidence | Confidence | Action for the next increment |
| --- | --- | --- | --- | --- |
| 1 | Transcribe requirements at kickoff | 11 → 85 requirement IDs after the 11/21 audit; C1–C6 created | Validated | Make the traceability CSV a kickoff artifact and review it at every sprint boundary |
| 2 | Separate shall/should | 44 Met / 41 Partial / 0 Missing with the modality column guiding priority | Supported | Keep the modality column in the traceability matrix |
| 3 | Local-first platform | DEC-005 migration cost ~1 week but removed an external dependency and enabled offline tests | Validated | Prototype the full stack locally before committing to a hosted service |
| 4 | Mockable data seam | 455 tests in 2.3 s; suite grew to cover nearly every endpoint | Validated | Keep the seam; add an integration variant that asserts persisted state |
| 5 | Extract modules early | `ticket_routes.py` is testable; `app.py` remains a monolith | Supported | Convert one module per sprint to a Blueprint |
| 6 | Decision log | 22 decisions with dates and rationale; no re-litigation observed | Validated | Continue the DEC-NNN practice from day one |
| 7 | Small PRs / foundation first | 50 PRs; C3↔C4 merge conflict; late integration | Supported | Land schema/auth/UI primitives before dependent feature PRs |
| 8 | Estimate and track consistently | 8,900 → 20,209 LOC; 280 → 83 logged hours | Validated | Estimate per component against the audit IDs; log hours weekly |
| 9 | System tests per increment | Three correctness gaps found only in the final live pass | Validated | Add an ST pass to each increment's definition of done |
| 10 | Test write paths | Shipment timestamps missing despite green tests | Validated | Assert database state after transitions in route tests |
| 11 | UI primitives first | Print/help coverage partial after C6 retrofit | Supported | Build shared print/help/message components with the first screen |
| 12 | Continuous notebook reconciliation | Final reconciliation found stale statuses and non-reconciling totals | Validated | Update §4/§6/§9/§11 in the same PR as the change |
| 13 | Balanced ownership | Uneven contribution; one main integrator | Supported | Assign module owner + secondary; rotate integration |

**Overall assessment.** The team's strongest practices were the **decision log**, the **offline automated suite**, and the **schema-as-code/migration harness**; together they made a large system auditable and safe to change. The weakest practices were **estimation and time tracking**, **deferring cross-cutting UI**, and **system-level write-path verification**; together they explain most of the schedule slip and the 41 partial requirements. The partials are not architectural dead ends — the data model and API patterns already support the missing surfaces — so the highest-value next increment is small and well understood: build the inventory write API/screens (R-012/R-013), stamp the shipment lifecycle timestamps and fix readiness (R-014), then close the print/help/invoice polish (R-015–R-017).

### 12.d. Conclusion

ICE TRACK delivers the client's initial tracking capability: secure role-based access, customers, order entry with reservations and status limits, inventory tracking with a disposition ledger, shipment tracking with boxes, vendors, rates, loss/damage and retention, trouble tickets with cross-module generation, and the required reports, print and help surface. Every one of the 85 class requirements is represented in the delivered system; 44 are fully met and 41 are partial, each with a named gap and a concrete disposition in §9. The final system test (6 pass, 9 partial, 0 unrecorded fail), 494 automated tests, clean lint and a successful production build support that assessment. The remaining work is documented, prioritized, and does not require re-architecting.

---

## Optional-Item Tracker

> [!tip] Grade Target
> At least **five optional items** from Sections 7, 8, and 10 are expected for an overall teamwork grade of A.

| Optional item | Included? | Location / link |
|---|:---:|---|
| 7.g. Top-level design review notes | ☒ | §7.g — final top-level design review (12/03/26) |
| 7.g. Detailed design review notes | ☒ | §7.g — final detailed data-model/screen review (12/03/26); also `docs/design/customer-maintenance.md` |
| 8.a. Code review notes | ☒ | §8.a — final delivery audit, six component rows with findings and actions (12/03/26) |
| 8.c. Unit test review notes | ☒ | §8.c — strengths, coverage gaps, and actions (12/03/26) |
| 8.f. Integration test review notes | ☒ | §8.f — environment notes and retest scope across four executions |
| 10.a. Test plan review notes | ☒ | §10.a — test-plan review table (12/03/26) |
| 10.b. Test procedure review/inspection notes | ☒ | §10.b — procedure review bullets (12/03/26) |
| 10.c. Test tool design review/inspection notes | ☒ | §10.c — tool design decisions and TT-001–TT-003 results |

**Optional items completed:** 8 / 5 minimum

---

## Appendix / Supporting Artifacts
 
- **Requirements traceability matrix:** `docs/audit/requirements-traceability.csv` (105 rows: 85 class requirement IDs plus the notebook/process IDs, with evidence and status; local working file, gitignored by `docs/audit/*`)
- **Requirements audit and issue brief:** `meeting-notes/ICE_TRACK_AGENT_AUDIT_BRIEF.md`; implementation plan and ticket bodies in `docs/audit/implementation-plan.md` and `docs/audit/issues/`
- **Decision log:** `meeting-notes/DECISIONS.md` (DEC-002–DEC-023)
- **Project schedule and risk register:** this notebook, §4.b and §9 (the schedule is maintained in GitHub Workspace; the risk register lives here because it is a graded deliverable)
- **Meeting notes:** `meeting-notes/9.10.md`, `9.15.md`, `9.17.md`, `11.22-issue11-api-auth-inventory-fix.md`
- **Database documentation and ERD:** `docs/database/schema-overview.md`, `docs/database/erDiagramCurrent.png`
- **Design artifacts:** `ui-sketches/*.jpg`, `docs/design/customer-maintenance.md`, UML component architecture and ERD links in §7
- **Schema verification harness:** `backend/db/verify/verify_c1_schema.sh`; migrations `backend/db/init/`, rollbacks `backend/db/down/`
- **Demo dataset:** `make demo` (rebuilds the six-month presentation data; PR #50)
