
# Project Notebook

### GitHub Repository: https://github.com/aacayanan/cookies-n-cream
## Submission Checklist

- [ ] Cover page completed
- [ ] Signature page completed
- [ ] Project plan documented
- [ ] Development estimate updated
- [ ] Labor-hour estimate updated
- [ ] Requirements updated
- [ ] Design artifacts included
- [ ] Code and test artifacts included
- [ ] Risk status updated
- [ ] Independent system test documented
- [ ] Team timesheets updated
- [ ] At least five optional review items included for an overall teamwork grade of A

---

## 1. Cover Page

### Deliverable Milestone

**Milestone:**  Initial Project Plan and Requirements Specification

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

**Date:**  10/29/2026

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
- **Hosting/deployment model: ** Everything runs locally: the database is a Docker Compose `db` service (schema auto-applies from `backend/db/init/01_schema.sql`), and the frontend and Flask backend run locally. The class deliverable is local-only; no deployment is planned.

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

### 4.b. Schedule

**Scheduling tool:**  GitHub Workspace


#### Third-Level Development Tasks

| WBS ID | Major activity     | Third-level task                                                           | Lead                | Planned start | Duration | Predecessor(s) | Successor(s) | Critical path? | Progress/status |
| ------ | ------------------ | -------------------------------------------------------------------------- | ------------------- | ------------- | -------- | -------------- | ------------ | :------------: | --------------- |
| 1.1    | Project planning   | Confirm scope, requirements, and user flow                                 | Alex / Alex         | Week 1        | 2 days   | None           | 1.2, 1.3     |       x        | Completed       |
| 1.2    | Design             | Create dashboard, navigation, and main screen designs                      | Matthew             | Week 1        | 5 days   | 1.1            | 1.4          |       x        | Completed       |
| 1.3    | Technical setup    | Configure React, Flask, Supabase, GitHub Workspace, and local envrionments | Tony / Nico         | Week 1        | 5 days   | 1.1            | 1.4          |       x        | Completed       |
| 1.4    | Core development   | Implement navigation, login, user roles, and dashboard                     | Aaron / Tony        | Week 2        | 5 days   | 1.2, 1.3       | 1.5          |                | In progress     |
| 1.5    | Core workflow      | Implement customer creation, order entry, and inventory checking           | Tony / Nico         | Week 3        | 7 days   | 1.4            | 1.6          |                | In progress     |
| 1.6    | Tracking ffeatures | Implement shipping tracking, activity logs, and trouble tickets            | Alex / Tony         | Week 4        | 7 days   | 1.5            | 1.7          |                | Not started     |
| 1.7    | Testing            | Create and execute test cases, fix defects, and verify requirements        | Patricia            | Week 5        | 5 days   | 1.6            | 1.8          |                | In progress     |
| 1.8    | Finalization       | Complete documentation, final corrections, and demonstration preparation   | Aaron / All members | Week 6        | 5 days   | 1.7            | None         |                | Not started     |

#### Critical Path

**Critical-path tasks:**  1.1 -> 1.3 -> 1.4 -> 1.5 -> 1.6 -> 1.7 -> 1.8
**Expected project duration:**  Approximately six weeks
**Schedule constraints:**  Team members class and work schedules, time required to learn the technology stack, dependency on database and backend setup, testing time, and possible changes to project requirements.

#### Progress Against Plan

| Measure       |                           Planned |                     Actual to date | Variance | Notes                                                                                        |
| ------------- | --------------------------------: | ---------------------------------: | -------: | -------------------------------------------------------------------------------------------- |
| Software size |            Approximately 8900 LOC |                   Not measured yet |      N/A | Initial estimate from the software size section                                              |
| Labor hours   | To be tracked by each team member |                          48 hours |      N/A | Tracked in §11 Team Timesheets; as of 12/02/26                                                          |
| Schedule      |     Six week development schedule | Planning and setup are in progress |      TBD | Frontend and backend setup, requirements, testing, design, database tasks have been assigned |

---

## 5. Total Labor-Hour Estimate

> [!warning] Living Section
> Update this section in subsequent deliverables.

| WBS ID / Task                               | Team member or role      | Estimated hours | Actual hours | Remaining hours | Notes                                                                           |
| ------------------------------------------- | ------------------------ | --------------: | -----------: | --------------: | ------------------------------------------------------------------------------- |
| 1.1 Scope, requirements, and user flow      | Aaron / Alex             |              20 |            1 |              19 | Includes project scope and requirements organization                            |
| 1.2 Screen and dashboard design             | Matthew / Nico            |              20 |            2 |              18 | Includes dashboard, navigation, and main-screen designs                         |
| 1.3 Technical and repository setup          | Tony / Nico / Marcos / Aaron |          40 |           11 |              29 | Includes React, Flask, Supabase, GitHub Workspace, and configuration management |
| 1.4 Login, roles, navigation, and dashboard | Aaron / Tony             |              45 |           15 |              30 | Initial frontend and backend integration; B1 RBAC + invitation flow (12/01/26)  |
| 1.5 Customer, order, and inventory features | Tony / Nico / Aaron      |              50 |            7 |              43 | Includes customer records, order entry, and inventory checking; C1 schema foundations and C2 customers module (12/02/26) |
| 1.6 Shipment tracking and trouble tickets   | Alex / Tony              |              40 |            4 |              36 | Includes activity logs and issue tracking                                       |
| 1.7 Test planning and execution             | Patricia / Aaron         |              35 |            8 |              27 | Includes test cases, requirements coverage, and defect testing                  |
| 1.8 Documentation and final demonstration   | Aaron / All members      |              30 |            0 |              30 | Includes project documentation and presentation preparation                     |
| **Total**                                   |                          |         **280** |       **48** |         **232** | Actuals rolled up from §11 Team Timesheets as of 12/02/26                        |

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

**Update (12/02/26, ticket C2 — Customers):** The Customers module is live end-to-end against the local Postgres (REQ-005, UC-04, ORD-002). Five org-scoped routes cover list/detail/create/update/delete: both roles read their own organization's customers, while create/update/delete are admin-only (DEC-002). Each customer stores a `preferred`/`ok`/`shaky` status plus separate shipping and billing address rows; names are free text stored verbatim, so hyphenated components survive (GEN-013, e.g. "Mary-Jane Smith-Lee"). Validation requires a name and shipping address line 1, restricts status to the enum values, and format-checks an optional email (GEN-010); billing defaults to shipping. Search uses the DEC-020 syntax — `*` any run and `?` one character, with literal `%`/`_` escaped — translated to a bound `ILIKE` across name, email, and phone (GEN-014, UT-028). Deletes are hard deletes and return 409 when an order references the customer. The previously mock-only `Customers`/`CustomerNew`/`CustomerDetail` pages now read and write the API through `frontend/src/lib/customers-api.js`; the placeholder data module was removed, and Add/Edit/Delete are hidden for members (the backend enforces regardless). 105 pytest cases pass offline (1 skipped: the real-Postgres schema check); the CRUD, validation, search, RBAC, 409, and 503 paths were also exercised against the live database.

**Update (11/22/26):** Data endpoints are now enforced server-side: a `login_required` decorator on the backend verifies the `Authorization: Bearer` token against Supabase Auth and rejects unauthenticated, invalid, or expired requests with 401 (`/api/health`, `/api/login`, and `/api/signup` remain public). The `/api/inventory` table-name mismatch was fixed (`inventory_items`), and CORS is restricted to a configurable origin allowlist (`CORS_ORIGINS`). This closes the API-side halves of risks R-002 and R-005.

**Update (12/02/26, ticket C3 sub-issue #34 — order logic):** The pure business rules the C4 sub-ticket left blocked on C3 now exist as a standalone module, `backend/order_logic.py`, with 24 offline unit tests (`backend/tests/test_order_logic_unit.py`, UT-072–UT-079). It covers: deriving unshipped/partial/full fulfillment from shipped box quantities (no stored flag, DEC-021); consuming and restoring `quantity_committed` when box quantities change (partial shipments leave the balance reserved); summing rate-derived shipping cost (client costs never used); ORD-014 post-shipment billing on modify/cancel via an explicit `shipping_adjustment_amount` (positive = charge due, negative = refund); ORD-015 payment-date sync to `shipments.payment_received_at`; handling the C4 retention guard (`ICE01` → 409) during order teardown; and the read-only `GET /api/orders` shape the shipment form depends on. **Not yet done:** the module is not wired into `app.py` — the `/api/orders` create/modify/cancel routes, the reservation transaction and the order-module UI are still open under C3 (issue #17). The earlier route-level test file `test_order_logic.py` exercises those unbuilt routes and fails until they exist, so it is tracked as planned (UT-030–UT-032), not passing.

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

| Requirement ID | Functional area / feature / use case                | Requirement                         | Allocation (Hardware/System Software/Application Software/User Process) | Increment/evolution | Priority    | Status |
| -------------- | --------------------------------------------------- | ----------------------------------- | ----------------------------------------------------------------------- | ------------------- | ----------- | ------ |
| REQ-001        | User account invitation and onboarding              | Application Software / User Process | Sprint 1                                                                | High                | Implemented (B1, 12/01/26) |        |
| REQ-002        | Secure login and logout                             | Application Software                | Sprint 1                                                                | Critical            | In progress |        |
| REQ-003        | Role-based access for administrators and members    | Application Software                | Sprint 1                                                                | Critical            | Implemented (B1, 12/01/26) |        |
| REQ-004        | Dashboard and navigation                            | Application Software                | Sprint 1                                                                | Critical            | In progress |        |
| REQ-005        | Customer creation and customer viewing              | Application Software / User Process | Sprint 1                                                                | High                | Implemented (C2, 12/02/26) |        |
| REQ-006        | Order entry and order status management             | Application Software / User Process | Sprint 2                                                                | Critical            | Proposed    |   In progress (C3 logic helpers + unit tests 12/02/26; routes and UI pending)     |
| REQ-007        | Inventory checking and updating                     | Application Software / User Process | Sprint 2                                                                | Critical            | Proposed    |        |
| REQ-008        | Shipment tracking and activity logs                 | Application Software / User Process | Sprint 2                                                                | High                | In progress |        |
| REQ-009        | Trouble-ticket creation and tracking                | Application Software / User Process | Sprint 3                                                                | High                | Proposed    |        |
| REQ-010        | Administrative metrics and account management       | Application Software                | Later increment                                                         | Medium              | Proposed    |        |
| REQ-011        | Data validation, error handling, and basic security | Application Software                | Sprint 1 and later increments                                           | Critical            | In progress |        |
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

**Analysis:**
The requirements are organized around the main ICE TRACK workflow and can be allocated to React frontend components, Flask backend services, PostgreSQL database structures (locally hosted since 12/01/26 — DEC-005), and user processes. The requirements will be refined as the team completes the screen designs, database schema, test plan, and sprint implementation.

#### Quantitative Requirements Summary

| Functional area                          | Initial count | Added | Deleted | Changed | Final count entering top-level design |
| ---------------------------------------- | ------------: | ----: | ------: | ------: | ------------------------------------: |
| Dashboard and navigation                 |               |       |         |         |                                       |
| Customer and order management            |               |       |         |         |                                       |
| Inventory management                     |               |       |         |         |                                       |
| Shipment tracking and activity logs      |               |       |         |         |                                       |
| Trouble-ticket management                |               |       |         |         |                                       |
| Validation, security, and error handling |               |       |         |         |                                       |
| **Total**                                |         **0** | **0** |   **0** |   **0** |                                 **0** |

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
| Flask REST API (`backend/app.py`) | Single backend service owning auth, roles, and data access | `/api/health`, `/api/login`, `/api/logout`, `/api/inventory`, `/api/invitations` (create/list, org-admin-only), `POST /api/invitations/<token>/accept` (public); `/api/signup` retired (410). Request validation, honest error mapping, bcrypt password hashing (`backend/auth_store.py`), session issuance/verification/revocation, DEC-004 idle timeout, per-request profile checks + `require_role` (GEN-005, DEC-002 matrix) | React SPA (client), local Postgres (server) | JSON over HTTP from the frontend; psycopg 3 via the `backend/db/connection.py` seam |
| Local Postgres (`db` Docker service) | Relational database, Postgres 17 | 12 tables (`users`, `sessions`, `organizations`, `profiles`, `invitations`, `customers`, `inventory_items`, `orders`, `order_items`, `shipments`, `shipment_events`, `trouble_tickets`), 5 enums, `set_updated_at` triggers, indexes | Flask REST API | `DATABASE_URL` (localhost:5432 host-side, `db:5432` inside Compose) |
| Schema-as-code (`backend/db/init/01_schema.sql`) | Versioned schema, auto-applied on first container start | Tables, enums, indexes, triggers; manual fallback `psql "$DATABASE_URL" -f ...` | Local Postgres | `docker-entrypoint-initdb.d` mount |

### 7.b. Database Design

**Entity-relationship diagram:**

[database-erd.pdf](https://github.com/user-attachments/files/34155091/database-erd.pdf)

**Source:** `backend/db/init/` — `01_schema.sql` (ported 12/01/26 from `supabase/migrations/20261024000000_initial_schema.sql`, original authored by Marcos Munez, commit `491aada`, 10/25/26) plus `02_20261202_c1_schema_expansion.sql` (ticket C1, 12/02/26). The schema defines **17 tables** (the original 8 plus `users`, `sessions`, `organizations`, `invitations`, `customer_addresses`, `product_flavors`, `container_sizes`, `planned_receipts`, and `inventory_movements`) and **10 enums** (`user_role`, `order_status`, `shipment_status`, `ticket_priority`, `ticket_status`, `customer_status`, `customer_address_kind`, `inventory_movement_type`, `inventory_disposition`, `planned_receipt_status`), auto-applied by the Compose `db` service on first start in filename order.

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
| order_items | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Line-item identifier |
| order_items | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order this line belongs to |
| order_items | inventory_item_id | uuid | NOT NULL, on delete restrict | ☐ | inventory_items(id) | ☑ | Item ordered |
| order_items | quantity | integer | NOT NULL, > 0 | ☐ | | ☐ | Units ordered |
| order_items | unit_price | numeric(12,2) | NOT NULL, ≥ 0 | ☐ | | ☐ | Price per unit at time of order |
| order_items | line_total | numeric(12,2) | generated always as `quantity * unit_price` stored | ☐ | | ☐ | Computed line total |
| order_items | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| order_items | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
| shipments | id | uuid | NOT NULL, default `gen_random_uuid()` | ☑ | | ☐ | Shipment identifier |
| shipments | org_id | uuid | NOT NULL, on delete restrict | ☐ | organizations(id) | ☑ | Owning organization |
| shipments | order_id | uuid | NOT NULL, on delete cascade | ☐ | orders(id) | ☑ | Order being shipped |
| shipments | carrier | text | | ☐ | | ☐ | Shipping carrier name |
| shipments | tracking_number | text | unique | ☐ | | ☑ | Carrier tracking number |
| shipments | status | shipment_status | NOT NULL, default `pending` | ☐ | | ☑ | Current shipment status |
| shipments | shipped_at | timestamptz | | ☐ | | ☐ | Time the shipment left |
| shipments | estimated_delivery_date | date | | ☐ | | ☐ | Estimated delivery date |
| shipments | delivered_at | timestamptz | check ≥ shipped_at | ☐ | | ☐ | Actual delivery time |
| shipments | created_by | uuid | on delete set null | ☐ | profiles(id) | ☐ | Profile that created the record |
| shipments | created_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Record creation time |
| shipments | updated_at | timestamptz | NOT NULL, default now() | ☐ | | ☐ | Last update, maintained by trigger |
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

#### Backend order logic module (`backend/order_logic.py`)

*(New 12/02/26, C3 sub-issue #34.)* A framework-free module of pure functions: no Flask, no database, no auth, so the C3 routes can call it inside their transactions and the rules can be unit-tested without the DB seam.

| Function | Purpose | Requirement(s) |
|---|---|---|
| `derive_line_fulfillment` | Per order line: shipped vs. ordered quantity → `unshipped` / `partial` / `full`; remaining quantity clamped at 0 | REQ-006, REQ-008 |
| `sync_reservations_on_box_change` | Adjusts `quantity_committed` by the exact per-line delta between prior and new `shipment_box_items`; raises `INVALID_ORDER_ITEM` / `INVALID_SHIPPED_QUANTITY` (422) and `INSUFFICIENT_COMMITTED_STOCK` (409) | REQ-007, REQ-008 |
| `sum_incurred_shipping` | Sums `shipments.shipping_cost` (fallback: box costs); client-supplied costs are never used | REQ-008, DEC-021 |
| `apply_ord_014_post_shipment_billing` | On modify/cancel of an order with shipped activity, bills incurred shipping and records `shipping_adjustment_amount` (charge or refund) | ORD-014, DEC-007 interim |
| `sync_payment_date_to_shipments` | Records the order payment date and sets `payment_received_at` on all its shipments so the 30-day retention trigger can age them out | ORD-015, SHP-011 |
| `teardown_order_respecting_retention` | Maps the retention guard's SQLSTATE `ICE01` to `SHIPMENT_RETENTION_HOLD` (409); re-raises anything else | SHP-011 |
| `build_orders_response_for_shipments` | Builds the read-only `GET /api/orders` shape (items, customer, shipping totals, frozen destinations) without mutating customer addresses | GEN-030 |

Errors use one exception type, `OrderC4IntegrationError(code, message, status_code)`, so routes can translate failures to JSON uniformly.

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

#### API contract (Flask, `backend/app.py`)

*(Updated 12/01/26 for the local-Postgres migration; updated again 12/01/26 for B1 — RBAC + invitation flow; updated 12/02/26 for C2 — customers.)*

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
- **Landing page (`/`) is a placeholder** — basic hero + auth links for now; polish is deferred to a later pass.
- **Shipment page duplication risk**: Alex's draft (`Alex---Shipment-Tracking-page` branch) builds its own navbar/order-card styling; when merging, it should be rebased onto the shadcn/Tailwind shell and `NAV_ITEMS` instead of introducing a second navigation.

### 7.g. Design Review Notes *(Optional)*

- [ ] Top-level design review completed
- [ ] Detailed design review completed

| Date | Review type | Participants | Findings | Action items | Owner | Status |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

---

## 8. Code and Test

### 8.a. Code Review Notes *(Optional)*

| Date | Component / change | Reviewer(s) | Findings | Action items | Status |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

### 8.b. Unit Test Plan

Test suite: `backend/tests/` (pytest) — `test_login.py`, `test_signup.py`, `test_inventory.py`, `test_logout.py`, `test_idle_timeout.py`, `test_rbac.py`, `test_invitations.py`, `test_customers.py`, `test_customers_search.py`, `test_c1_schema.py`. Run with `cd backend && source env/bin/activate && python -m pytest tests/ -v`. The database seam is monkeypatched (`fake_db` fixture in `conftest.py` — a SQL-keyword router returning canned rows, with an `auth` fixture factory for admin/member callers), so no `.env` or live database is required. The one exception is `test_c1_schema.py` (added 12/02/26 with ticket C1): it applies the schema migrations against a **real** Postgres and is therefore skipped unless `TEST_DATABASE_URL` points at a throwaway database — the default run is offline and stays green. It is the pytest front end to the same assertions documented as IT-007–IT-012 in §8.e. The frontend has a small vitest suite (`cd frontend && npm test`) covering the pure session helpers with fake timers.

> [!note] Implemented vs. planned
> **UT-001–UT-011** (health/login) and **UT-033–UT-041** (signup) are implemented and passing as of build `c568b28` — 32 pytest cases (the validation rows are parametrized), executed 10/29/26. **UT-042–UT-047** (data-endpoint authentication, the inventory read, and CORS) are implemented and passing as of build `61f872e` — 45 pytest cases, executed 11/22/26. **Update 12/01/26:** the Supabase→local-Postgres migration rewrote the suite against the new DB seam — **55 pytest cases** now pass offline. Message changes ripple through older rows: 503 is now "Database is unavailable" (UT-010/UT-040/UT-045), the 403 unconfirmed-email case is removed (UT-033 — no email confirmation exists locally), signup no longer has an auto-sign-in fallback (UT-037 — the session is issued in the same transaction), and the session payload drops `refresh_token`. Logout and idle-timeout coverage (UT-012/UT-013/UT-015 territory) is now implemented and passing (`test_logout.py`, `test_idle_timeout.py` — controllable-clock tests), plus frontend vitest coverage for `isExpired`/`isIdle`. **Update 12/01/26 (B1):** **UT-016–UT-023** (role checks and the invitation lifecycle) are now implemented and passing (`test_rbac.py`, `test_invitations.py`) — **71 pytest cases** pass offline. Signup is retired per DEC-003, so `test_signup.py` was rewritten as a 410-retirement test (UT-034–UT-041 are superseded — no account is ever created through that route). **UT-026–UT-032** (customers, orders) were planned for endpoints not built yet — added by Patricia Alfonso in commit `0cf6f9c`, 10/28/26. **Update 12/02/26 (C1):** `test_c1_schema.py` adds the schema-migration check — it applies the baseline migration, the C1 forward migration and the C1 rollback against a real Postgres and runs the SQL assertions in `backend/db/verify/`. It is the one module that is **not** offline: it is skipped unless `TEST_DATABASE_URL` points at a throwaway database, so the default run at that point was **71 passed / 1 skipped**. The same checks are documented as IT-007–IT-012 in §8.e, because they exercise the real schema rather than the mocked seam. **Update 12/02/26 (C2):** **UT-024–UT-029** (customer create/validation/hyphenated names/status/search/404) and **UT-048–UT-052** (member write gate, delete/404/409, database-unavailable 503, glob translation) are now implemented and passing (`test_customers.py`, `test_customers_search.py`); the wildcard syntax is decided in DEC-020 (`*`/`?` glob → ILIKE). The default suite is **105 passed / 1 skipped**, and the customer pages now read/write the live API instead of mock data. **UT-030–UT-032** (orders) remain planned for C3.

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
| UT-030 | `POST /api/orders` | Order total calculation | Two line items (cost 100.00 and 50.00) plus shipping 10.00 | `POST /api/orders` | 201, total = 160.00 | REQ-006 |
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
| UT-072 | `derive_line_fulfillment` | Fulfillment is derived, never stored | Lines of 5 units: none shipped, 2 shipped, 3+2 shipped across two boxes | Call the function | `unshipped` / `partial` / `full`; quantities sum across boxes; remaining is clamped at 0 | REQ-006, REQ-008 |
| UT-073 | `sync_reservations_on_box_change` | Box changes move committed stock by the exact delta | Ordered 5, committed 5; ship 2; then reduce a box 3 → 1 (committed 2); then an unchanged box | Call the function for each case | Committed 5 → 3 (delta +2); 2 → 4 (delta −2); unchanged → no-op, empty delta map | REQ-007, REQ-008 |
| UT-074 | `sync_reservations_on_box_change` | Invalid shipments are rejected | Ship 6 of 5; unknown order item; ship 3 with committed 1 | Call the function for each case | `INVALID_SHIPPED_QUANTITY` 422; `INVALID_ORDER_ITEM` 422; `INSUFFICIENT_COMMITTED_STOCK` 409 with committed stock untouched | REQ-007, REQ-008 |
| UT-075 | `sum_incurred_shipping` | Shipping is summed from rate-derived costs | Shipment cost 40.00 plus a shipment with only box costs 5.10 + 4.90; empty list; 1.005 | Call the function | 50.00; 0.00; 1.01 (half-up rounding) | REQ-008 |
| UT-076 | `apply_ord_014_post_shipment_billing` | Post-shipment cancel/modify bills incurred shipping | Shipped order, shipment cost 40.00, billed 0 → cancel (client payload says total 0.01); partially shipped, subtotal 200, billed 15 → modify; billed 50, incurred 40 → modify | Call with each action | Cancel: status `cancelled`, billed 40.00, total 40.00; modify: total 240.00, adjustment +25.00; over-billed: adjustment −10.00 (refund); client payload ignored | ORD-014 |
| UT-077 | `apply_ord_014_post_shipment_billing` | Pre-shipment cancel zeroes charges; bad action rejected | Reserved order, no shipments → cancel; shipped order with action `refund` | Call the function | Status `cancelled`, total/shipping 0.00; `INVALID_ACTION` 400 | ORD-014 |
| UT-078 | `sync_payment_date_to_shipments` | Payment date reaches every shipment | Date string `2026-12-02`; naive datetime; aware ISO string | Call with two shipments each | Order `payment_date` is `2026-12-02`; each shipment gets `2026-12-02T00:00:00+00:00`; naive datetimes are treated as UTC; aware strings preserved | ORD-015, SHP-011 |
| UT-079 | `teardown_order_respecting_retention` | The retention guard is honored | Delete succeeds; error with `pgcode` `ICE01`; error whose message contains `ICE01`; unrelated `RuntimeError` | Call with each delete function | Success dict; `SHIPMENT_RETENTION_HOLD` 409 (both ICE01 forms); other error re-raised unchanged | SHP-011 |
| UT-080 | `build_orders_response_for_shipments` | `GET /api/orders` shape stays compatible with the shipment form | Order with lines, customer, one shipment at 40.00 (and one order with no shipments, stored shipping 7.50) | Call the function | Shipping 40.00, total 240.00, customer/items/destinations shaped as the form expects; no shipments → stored cost 7.50, total 107.50, default status `reserved` | GEN-030, REQ-008 |

### 8.c. Unit Test Review Notes *(Optional)*

- 

### 8.d. Unit Test / Retest Results

Executed 10/29/26 against build `c568b28` with `python -m pytest tests/ -v`: **32 passed** (0.16s). Rows UT-012–UT-032 are not executed — those endpoints are not implemented yet. Re-executed 11/22/26 against build `61f872e`: **45 passed** (0 failed) — the original 32 still pass, plus the new UT-042–UT-047 authentication/CORS cases. Re-executed 12/01/26 after the local-Postgres migration: **55 passed** — the suite was rewritten against the `db` seam (older result rows below reflect the Supabase-era messages and are superseded where noted in §8.b). Re-executed 12/01/26 after B1 (RBAC + invitation flow): **71 passed** (0 failed, ~2s, fully offline) — UT-016–UT-023 now covered by `test_rbac.py` and `test_invitations.py`, plus the signup 410-retirement test and updated login/inventory/logout/idle fixtures for the per-request profile check. Re-executed 12/02/26 after C1 (schema expansion): **71 passed, 1 skipped** (0 failed, ~2s, still fully offline) — no existing case changed, because the migration does not alter any column the current routes read; the one skipped module is `test_c1_schema.py`, which needs a real Postgres and is documented as IT-007–IT-012 in §8.e/§8.g. Run separately with `TEST_DATABASE_URL` set, that module reports **1 passed**. Re-executed 12/02/26 after C2 (customers): **105 passed, 1 skipped** (0 failed, ~2s, still fully offline) — UT-024–UT-029 are now covered by `test_customers.py` and `test_customers_search.py`, with the extra coverage recorded as UT-048–UT-052 (member write gate, delete/404, delete-with-orders 409, database-unreachable 503, glob translation). The same routes were exercised against the live Postgres in Docker (create a hyphenated customer with distinct addresses → search `Sm*` and `O*-Bri` → validation 400s → detail 404 → update upsert → delete 204 → subsequent 404).

| Test ID | Build/version | Execution date | Tester    | Actual result | Pass/fail | Defect ID | Retest result |
|---|---|---|-----------|---|:---:|---|---|
| UT-001 | c568b28 | 10/29/26 | Aaron     | 200, `{"status":"ok"}` — as expected | Pass | — | — |
| UT-002 | c568b28 | 10/29/26 | Aaron     | 400 for all missing-credential cases — as expected | Pass | — | — |
| UT-003 | c568b28 | 10/29/26 | Aaron     | 400 for all blank-credential cases — as expected | Pass | — | — |
| UT-004 | c568b28 | 10/29/26 | Aaron     | 400 for null credentials, no 500 — as expected | Pass | — | — |
| UT-005 | c568b28 | 10/29/26 | Aaron     | 400 for non-JSON and non-object bodies, no 500 — as expected | Pass | — | — |
| UT-006 | c568b28 | 10/29/26 | Aaron     | 200; auth client received stripped email — as expected | Pass | — | — |
| UT-007 | c568b28 | 10/29/26 | Aaron     | 200 with user and full session block — as expected | Pass | — | — |
| UT-008 | c568b28 | 10/29/26 | Aaron     | 401, `{"error":"Invalid email or password"}` — as expected | Pass | — | — |
| UT-009 | c568b28 | 10/29/26 | Aaron     | 401, invalid-credentials error — as expected | Pass | — | — |
| UT-010 | c568b28 | 10/29/26 | Aaron     | 503, `{"error":"Supabase is not configured"}` — as expected | Pass | — | — |
| UT-011 | c568b28 | 10/29/26 | Aaron     | 502, no stack trace leaked — as expected | Pass | — | — |
| UT-033 | c568b28 | 10/29/26 | Aaron     | 403, unconfirmed-email message — as expected | Pass | — | — |
| UT-034 | c568b28 | 10/29/26 | Aaron     | 400 with specific messages for all 6 invalid payloads — as expected | Pass | — | — |
| UT-035 | c568b28 | 10/29/26 | Aaron     | 400 for JSON array body, no 500 — as expected | Pass | — | — |
| UT-036 | c568b28 | 10/29/26 | Aaron     | 201; `email_confirm: True`, `full_name` in metadata, session returned — as expected | Pass | — | — |
| UT-037 | c568b28 | 10/29/26 | Aaron     | 201 with `session: null` and sign-in fallback message — as expected | Pass | — | — |
| UT-038 | c568b28 | 10/29/26 | Aaron     | 409, duplicate-email message — as expected | Pass | — | — |
| UT-039 | c568b28 | 10/29/26 | Aaron     | 400, weak-password reason — as expected | Pass | — | — |
| UT-040 | c568b28 | 10/29/26 | Aaron     | 503, not-configured message — as expected | Pass | — | — |
| UT-041 | c568b28 | 10/29/26 | Aaron     | 502, `{"error":"Account creation is unavailable"}` — as expected | Pass | — | — |
| UT-042 | 61f872e | 11/22/26 | Aaron     | 401 for all missing/malformed-header cases — as expected | Pass | — | — |
| UT-043 | 61f872e | 11/22/26 | Aaron     | 401, `{"error":"Invalid or expired token"}` — as expected | Pass | — | — |
| UT-044 | 61f872e | 11/22/26 | Aaron     | 200 with the row; query targeted `inventory_items` — as expected | Pass | — | — |
| UT-045 | 61f872e | 11/22/26 | Aaron     | 503, `{"error":"Supabase is not configured"}` — as expected | Pass | — | — |
| UT-046 | 61f872e | 11/22/26 | Aaron     | Health 200; login/signup 400 validation, no 401 — as expected | Pass | — | — |
| UT-047 | 61f872e | 11/22/26 | Aaron     | Allowed origin echoed; unlisted origin gets no `Access-Control-Allow-Origin` — as expected | Pass | — | — |
| UT-016 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Admin passes the `require_role` check (request reaches view validation, 400) — as expected | Pass | — | — |
| UT-017 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Member → `POST /api/invitations` → 403 "You do not have permission to perform this action"; nothing written — as expected | Pass | — | — |
| UT-018 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Missing profile row → 403 "Account is not configured"; unknown role string → 403 (deny-by-default) — as expected | Pass | — | — |
| UT-019 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Admin creates invitation → 201; stored token param is the SHA-256 hash ≠ raw token in `invite_url`; expiry ≈ +7 days; `org_id` forced to the caller's org — as expected | Pass | — | — |
| UT-020 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Member and unauthenticated create → 403/401 respectively — as expected | Pass | — | — |
| UT-021 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Blank email → 400; role outside member/admin → 400; duplicate pending invite → 409 — as expected | Pass | — | — |
| UT-022 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Valid token accept → 201; profile inserted with the invited role + org; invitation marked used in the same transaction — as expected | Pass | — | — |
| UT-023 | B1 (`feature/b1-rbac-orgs`) | 12/01/26 | Aaron     | Unknown token → 404; used → 410; expired → 410; short password → 400; duplicate email → 409; no account created in any failure case — as expected | Pass | — | — |
| UT-024 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | `POST /api/customers` with name, shipping, billing, status `preferred` → 201; both address rows written (kinds shipping/billing); the returned customer carries an id and both nested addresses — as expected | Pass | — | — |
| UT-025 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Missing name → 400 "Name is required"; missing shipping line 1 → 400 "Shipping address line 1 is required"; nothing written — as expected | Pass | — | — |
| UT-026 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | "Mary-Jane Smith-Lee" → 201 and stored unchanged in the insert parameters — as expected | Pass | — | — |
| UT-027 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Status `vip` → 400 listing preferred/ok/shaky; nothing written — as expected | Pass | — | — |
| UT-028 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | `GET /api/customers?search=Sm*` builds the bound pattern `%Sm%` across name/email/phone; returns Smith-Lee/Smyth, not Jones (and the live run returned Smith-Lee) — as expected | Pass | — | — |
| UT-029 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Unknown customer id → 404 "Customer not found"; a non-UUID id is also mapped to 404 — as expected | Pass | — | — |
| UT-048 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Member POST/PUT/DELETE → 403 "You do not have permission to perform this action" and `transaction_executes == []`; member GET → 200 — as expected | Pass | — | — |
| UT-049 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Delete → 204 with the SQL scoped to `(id, org)`; unknown id → 404 — as expected | Pass | — | — |
| UT-050 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | `ForeignKeyViolation` on delete → 409 "Customer has orders and cannot be deleted" — as expected | Pass | — | — |
| UT-051 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | `OperationalError` → 503 "Database is unavailable" — as expected | Pass | — | — |
| UT-052 | C2 (`feature/c2-customers-module`) | 12/02/26 | Aaron     | Glob translation: `Sm*`→`%Sm%`, `O*-Bri`→`%O%-Bri%`, `S?ith`→`%S_ith%`, `100% Co`→`%100\% Co%`, `under_score`→`%under\_score%`, `a\b`→`%a\\b%`, blank→`None` — as expected | Pass | — | — |
| UT-072 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | unshipped / partial / full derived correctly; quantities sum across boxes; remaining clamped at 0 — as expected | Pass | — | — |
| UT-073 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | Committed 5 → 3 (delta +2); 2 → 4 (delta −2); unchanged box → no-op — as expected | Pass | — | — |
| UT-074 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | 422 INVALID_SHIPPED_QUANTITY, 422 INVALID_ORDER_ITEM, 409 INSUFFICIENT_COMMITTED_STOCK; committed stock untouched — as expected | Pass | — | — |
| UT-075 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | 50.00 from shipment + box fallback; empty → 0.00; 1.005 → 1.01 — as expected | Pass | — | — |
| UT-076 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | Cancel → billed 40.00, total 40.00; modify → total 240.00, adjustment +25.00; over-billed → −10.00; client payload ignored — as expected | Pass | — | — |
| UT-077 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | Pre-shipment cancel → total/shipping 0.00; action `refund` → INVALID_ACTION 400 — as expected | Pass | — | — |
| UT-078 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | Shipments set to `2026-12-02T00:00:00+00:00`; naive datetime treated as UTC; aware string preserved — as expected | Pass | — | — |
| UT-079 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | `ICE01` via `pgcode` and via message → 409 SHIPMENT_RETENTION_HOLD; other errors re-raised — as expected | Pass | — | — |
| UT-080 | C3 #34 (`[branch]`) | 12/02/26 | Patricia  | Shipping 40.00 / total 240.00 with shipments; stored 7.50 / 107.50 without; default status `reserved` — as expected | Pass | — | — |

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

**Sequencing:** IT-001 → IT-002 establish the backend against the test instance; IT-003 → IT-004 add the UI layer on top; IT-005 and IT-006 are independent checks that gate the inventory fix (R-005) and API authentication work (R-002) respectively. **IT-007–IT-012** (added 12/02/26 with ticket C1) are independent of the rest: they exercise the schema directly against a scratch database in the Compose `db` container and need neither the backend nor the frontend running.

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

**Two defects the harness caught during development**, both fixed before the ticket was closed: an opening balance written directly to `inventory_items.quantity_on_hand` left the ledger and the counter disagreeing (the opening balance has to be a `receipt` movement), and the deactivation check was written in the direction "inactive implies a deactivation timestamp", which made the rollback-then-re-apply round trip fail.

---

## 9. Risk Status and Open Issues

> [!warning] Living Section
> Update risks, unanswered questions, and resolution plans in subsequent deliverables.

| Risk / issue ID | Description | Category | Probability | Impact | Priority | Mitigation / resolution plan | Owner | Target date | Status |
|---|---|---|---|---|---|---|---|---|---|
| R-001 | All 8 tables have row-level security **enabled with no policies**, and the backend's `service_role` key bypasses RLS entirely — until policies exist, any client-side access is denied outright, and a leaked secret key would expose every table. Blocked on the admin/member permissions being defined (REQ-003). | Security | Medium | High | High | Define the admin/member permission matrix per entity, then write RLS policies in a new timestamped migration. Keep `service_role` backend-only (`.env` is gitignored, never sent to the frontend). **Update 11/27:** matrix decided — see DEC-002/DEC-002b in `meeting-notes/DECISIONS.md`; members are customer organizations with own-organization-only record visibility. **Closed 12/01/26 (B1):** access control is enforced in the API layer instead of RLS (DEC-005 — the backend is the only DB client; the DEC-002 revision records this supersession): per-request profile checks, `require_role`, org-scoped queries, plus an `organizations` tenancy layer. RLS itself stays dropped by design. | Alex (permissions) / Nico (policies) | Week 3 | Closed (B1, 12/01/26) |
| R-002 | API endpoints (e.g. `GET /api/inventory`) have no server-side authentication, and Flask runs with wide-open CORS (`CORS(app)`) — any origin can call any endpoint today. Harmless while only auth endpoints exist, but becomes a data-exposure risk the moment real records are served. | Security | High | High | High | Validate Supabase JWTs on protected routes (the reserved `SUPABASE_JWKS_URL` is for exactly this) and restrict CORS to the frontend origin. **Update 12/01/26:** auth is now local (`login_required` resolves session tokens against the `sessions` table — no Supabase JWTs); same protection, simpler mechanism. **Closed 12/01/26 (B1):** the remaining role-based 403 checks are implemented (`require_role` + per-request profile loads) and verified end-to-end (member → admin op = 403, deactivation bars the next request). New data endpoints must stack `login_required` + `require_role` per the matrix. | Tony / Nico | Week 3 | Closed (B1, 12/01/26) |
| R-003 | Sessions are stored in `localStorage` with **no refresh flow** — once `expires_at` passes, users hit a dead session, and a token in `localStorage` is readable by any injected script (XSS). | Technical | High | Medium | Medium | Implement the refresh-token flow (TODO in `frontend/src/lib/auth.js`) before login/signup are called done; revisit httpOnly cookies as a hardening step before launch. | Aaron | Week 3 | Open (documented in code) |
| R-004 | Requirements call for administrator-issued invitations (REQ-001, UC-01), but the shipped flow is open self-service signup — requirements and implementation have diverged. | Requirements / Scope | High | Medium | Medium | Either build the invitation flow before auth is declared complete, or get stakeholder sign-off to re-scope REQ-001 as self-service signup for this deliverable. **Update 11/27:** decided — build the invitation flow (option A); open signup is removed. See DEC-003 in `meeting-notes/DECISIONS.md`. | Alex / Aaron | Week 3 | Closed (DEC-003, 2026-11-27) |
| R-005 | `GET /api/inventory` queries a table named `Inventory`, but the schema defines `inventory_items` — the endpoint returns 500 whenever it is exercised against the real database. | Quality | High (when used) | Low | Low | Rename the query to `inventory_items`; guard the mismatch with tests. **Done 11/22/26 (commit `61f872e`, PR #22):** query renamed and unit tests assert the table name. **Closed 12/01/26:** live read verified against the real database during the B1 end-to-end checks (200 as both admin and member). | Tony | Week 3 | Closed |
| R-006 | Alex's shipment-tracking branch diverged before the route restructure and shadcn adoption (own navbar, own CSS, old routes) — merging it as-is would create a second navigation and conflict with `AppLayout`/`NAV_ITEMS`. | Technical / Integration | Medium | Medium | Medium | Rebase `Alex---Shipment-Tracking-page` onto current `main`; port the sketch's content into `AppLayout` + shadcn components instead of carrying parallel styles. | Alex / Aaron | Week 3 (before merge) | Open |
| R-007 | The unit test plan (UT-001–UT-041) far exceeds implemented coverage: UT-012–UT-032 target endpoints that do not exist yet (logout, auth guards, roles, invitations, customers, orders). Defects could slip through those areas. | Quality | Medium | Medium | Medium | Track implemented vs. planned explicitly (done in §8.b); pair every new endpoint with its planned test rows in the same PR. | Patricia | Week 5 | In progress (plan tracked) |
| R-008 | Local and hosted Supabase configurations drifted: `config.toml` disables email confirmations locally, but the hosted project has them on — this already caused the "confirm email" bug during signup testing. | Configuration | Low | Medium | Low | **Closed 12/01/26:** Supabase removed entirely (DEC-005) — self-managed auth has no hosted/local configuration to drift. | Nico | Done | Closed (migration) |
| R-009 | User accounts created before the admin-API change exist on the hosted project as unconfirmed and cannot log in (observed during live testing 10/29). | Operations | Low | Low | Low | **Closed 12/01/26:** the hosted project is abandoned (DEC-005, local Postgres, fresh schema) — the affected accounts are moot. | Aaron | Done | Closed (migration) |

### Areas Needing Further Analysis

- ~~Admin vs. member permission matrix per table/operation — this blocks R-001 (RLS policies) and REQ-003; needs a decision before Week 3.~~ **Resolved 11/27** — see DEC-002/DEC-002b in `meeting-notes/DECISIONS.md` (members are customer organizations; strict own-organization visibility). ~~Remaining analysis: owning-organization schema migration design (ticket B1).~~ **Done 12/01/26 (B1):** org-based revision of DEC-002 decided and implemented — `organizations` table, `org_id` columns, API-layer enforcement (see the B1 revision subsection in DECISIONS.md).
- ~~Idle-timeout configuration ownership and reset semantics (GEN-008) — who may configure the interval, what input resets it, how sessions behave across tabs.~~ **Resolved 11/27** — see DEC-004 in `meeting-notes/DECISIONS.md`: **5-minute default**, configurable by the administrator through an easy admin-facing control; any authenticated API request resets the timer; one shared timer across tabs; expiry returns 401 and redirects to `/login`.
- Session storage strategy: keep `localStorage` (simple, XSS-exposed) vs. move to httpOnly cookies (more infrastructure) before launch. *(Update 12/01/26: expiry + idle sign-out now enforced on both sides; refresh intentionally deferred — this item remains open only for the httpOnly-cookie hardening option.)*
- ~~Token refresh design: silent client-side refresh vs. proxying refreshes through the Flask backend.~~ **Resolved 12/01/26 (A2):** no refresh endpoint — expired sessions sign the user out gracefully (ticket-approved option).
- ~~Production deployment target — today everything runs locally with only Supabase in the cloud; hosting for frontend and backend is undetermined (noted in §3.b).~~ **Resolved 12/01/26 (DEC-005):** the deliverable is local-only by decision — the app now runs entirely locally (Docker Compose Postgres + local Flask/Vite); no hosting target needed.
- ~~Which hosted Supabase auth settings do we standardize on (confirm-email off?), and who documents them? (R-008)~~ **Resolved 12/01/26 (DEC-005):** Supabase removed — self-managed auth has no hosted settings to standardize.
- ~~Reconcile the `Inventory` / `inventory_items` naming once and for all (code vs. schema).~~ Resolved 11/22/26 (commit `61f872e`) — the code now uses the schema's `inventory_items` everywhere, with tests asserting it.
- ~~Wildcard syntax for customer name search (GEN-014) — the audit brief reused the number "DEC-005", but no decision existed.~~ **Resolved 12/02/26 (DEC-020):** `*` matches any run and `?` exactly one, translated to a bound SQL `ILIKE` across name/email/phone; literal `%`/`_` are escaped.

### Unanswered Questions

- [x] Do we keep self-service signup alongside the invitation flow when it is built, or does it replace one of them? (R-004) — **Answered 11/27 (DEC-003):** invitation flow replaces open signup entirely; `/api/signup` is removed.
- [ ] Must the backend validate JWTs before any non-auth data endpoint goes live, or is the open-API phase acceptable until launch? (R-002)
- [ ] Do we keep self-service signup alongside the invitation flow when it is built, or does it replace one of them? (R-004)
- [x] Must the backend validate JWTs before any non-auth data endpoint goes live, or is the open-API phase acceptable until launch? (R-002) — **Resolved 11/22/26:** all data endpoints now enforce JWT validation via the `login_required` decorator (commit `61f872e`); new data endpoints must be decorated before they go live.
- [x] Which hosted Supabase auth settings do we standardize on (confirm-email off?), and who documents them? (R-008) — **Answered 12/01/26 (DEC-005):** Supabase removed entirely; auth is self-managed locally.
- [ ] Disposition of Alex's branch: rebase onto the shadcn shell, or treat the sketch as design-only and rebuild the page? (R-006)

---

## 10. Independent System Test

> [!important]
> Your team prepares **10.a–10.c** for your system. Include **10.d** from the team that independently tested your system.

### 10.a. Test Plan / Strategy

#### Requirements Test Strategy

| Requirement ID | Test method | Test level/type | Tools required | Test data required | Planned test case(s) |
|---|---|---|---|---|---|
| REQ-001 | Admin invites, invitee accepts, invitee logs in; used/expired/unknown tokens rejected | Unit + system | pytest, Docker Compose, Chrome | Seeded admin; unique invitee emails | UT-019–UT-023, ST-001 |
| REQ-002 | Login, logout, idle timeout, session expiry | Unit + integration + system | pytest, Docker Compose, Chrome | Valid and invalid credentials | UT-001–UT-011, IT-001–IT-004, ST-002 |
| REQ-003 | Admin vs. member permission matrix; deactivated account barred | Unit + system | pytest, Chrome | One admin and one member in the same org; a second org | UT-016–UT-018, UT-048, ST-003 |
| REQ-004 | Dashboard and navigation render per role | System (manual) | Chrome | Logged-in admin and member | ST-004 |
| REQ-005 | Customer create, view, edit, delete, validation, wildcard search | Unit + system | pytest, Chrome | Hyphenated name, `Sm*` search, customer with an order | UT-024–UT-029, UT-048–UT-052, ST-005 |
| REQ-006 | Order entry, server-side totals, credit limits, cancellation, payment date | Unit (logic only) + system | pytest, Chrome | Customers (preferred/ok/shaky), products, tampered totals | UT-030–UT-032 (planned), UT-072–UT-080, ST-006 |
| REQ-007 | Inventory check, committed vs. available, planned receipts, movement ledger | Unit + integration + system | pytest, Docker Compose, Chrome | Seeded inventory and planned receipts | UT-044, IT-005, IT-009–IT-011, ST-007 |
| REQ-008 | Shipments with boxes, vendors, rates, activity history, retention, reports | Unit + integration + system | pytest, Docker Compose, Chrome | Order with lines, shipping catalogue, vendor and rate | UT-053–UT-071, IT-013–IT-018, ST-008 |
| REQ-009 | Trouble ticket raised from a lost/damaged box | Unit + integration + system | pytest, Docker Compose, Chrome | Shipment with a damaged box | UT-060, UT-061, IT-016, ST-009 |
| REQ-010 | Administrative metrics and account management | System (manual) | Chrome | Admin account | ST-010 |
| REQ-011 | Validation, honest error messages, unauthenticated access, CORS | Unit + integration + system | pytest, Chrome, browser dev tools | Blank/null inputs, no token, expired token, unlisted origin | UT-002–UT-006, UT-042–UT-047, IT-006, ST-011 |


#### Informal Test-Planning Notes

- Three layers, cheapest first: offline pytest unit tests (database seam mocked), integration tests against a real local Postgres (Compose `db` service and the schema verification harness in 10.c), then manual system tests in the browser against the full local stack.
- System tests run against a freshly reset stack, using the README's reset sequence: `docker compose down -v`, `docker compose up -d db`, `docker compose exec backend python db/seed_dev.py` (admin plus the shipping catalogue), then `docker compose exec backend python db/seed_demo_shipment.py` (a demo customer, order and shipment, because order entry is not built yet). A second member is created through the invitation flow, so results are repeatable.
- Environment per the README: Python 3.11, Node 24, npm 11, Docker Desktop; run the full stack with `docker compose up --build` (frontend `http://localhost:5173`, backend `http://localhost:5000`).
- Requirements whose features are not built (REQ-006 routes and UI, REQ-009 ticket management, REQ-010) are still planned. Their system tests are expected to fail and are recorded as release blockers, not removed.
- Severity scale used in 10.d: 1 = blocks a core workflow or exposes data, 2 = major feature wrong with no workaround, 3 = minor or has a workaround, 4 = cosmetic.
- Known environment quirks: macOS AirPlay claims host port 5000 (use another port); Vite binds IPv6 only, so browser tests use `localhost`, not `127.0.0.1`.

#### Test Plan Review Notes *(Optional)*

| Date | Reviewer(s) | Findings | Action items | Owner | Status |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

### 10.b. Test Procedures

Each case is run on the reset stack described above. Roles: **Admin** = the seeded `admin@dev.local` (default password `dev-admin-123`, overridable through `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD`); **Member** = an account invited by that admin.

##### Test Case `ST-001` — Invitation onboarding

| Field | Details |
|---|---|
| Description | An admin invites a member, who accepts and logs in |
| Requirements tested | REQ-001, REQ-003 |
| Preconditions | Stack running; seeded admin exists; invitee email unused |
| Inputs / test data | `member1@example.com`, role member, password of 8+ characters |
| Tools / environment | Chrome, local stack |
| Expected result | One-time invite link shown; account created with the invited role and org; reusing the link shows "already been used"; a short password is rejected |
| Pass/fail criteria | All four observations match |

**Procedure:**

1. Log in as Admin, open Invitations, create an invitation for the test email.
2. Copy the link, open it in a private window, enter name and password, submit.
3. Confirm the new member lands on the dashboard without the Invitations page.
4. Open the same link again; confirm the used-invitation error.

##### Test Case `ST-002` — Login, logout, idle timeout

| Field | Details |
|---|---|
| Description | Credentials are checked, logout ends the session server-side, idle sessions expire |
| Requirements tested | REQ-002, REQ-011 |
| Preconditions | Admin account exists |
| Inputs / test data | Correct and wrong passwords; idle timeout set low (`SESSION_IDLE_TIMEOUT`) for the test |
| Tools / environment | Chrome, dev tools network tab |
| Expected result | Wrong password shows "Invalid email or password"; logout then re-using the old token gets 401; idle past the timeout redirects to `/login` |
| Pass/fail criteria | All three behaviors observed |

**Procedure:**

1. Log in with a wrong password, then the correct one.
2. Copy the session token, click Sign out, then call a data endpoint with the old token.
3. Log in again, stay idle past the timeout, and click a link.

##### Test Case `ST-003` — Role enforcement

| Field | Details |
|---|---|
| Description | Members cannot perform admin-only actions; own-organization visibility holds |
| Requirements tested | REQ-003, REQ-011 |
| Preconditions | Admin and member in org A; a second org B with a customer |
| Inputs / test data | Member session; org B customer id |
| Tools / environment | Chrome, dev tools |
| Expected result | Member has no Add/Edit/Delete, Invitations or Shipping settings controls; direct admin API calls return 403; org B data is not visible to org A |
| Pass/fail criteria | Server returns 403/404 even when the UI hides the control |

**Procedure:**

1. Log in as Member and review the sidebar and the Customers page.
2. Call `POST /api/invitations`, `DELETE /api/customers/<id>` and `POST /api/shipping/regions` with the member token.
3. Request an org B customer id as an org A user.

##### Test Case `ST-004` — Dashboard and navigation

| Field | Details |
|---|---|
| Description | Each role sees the correct navigation and a working dashboard |
| Requirements tested | REQ-004 |
| Preconditions | Admin and member accounts |
| Inputs / test data | None |
| Tools / environment | Chrome |
| Expected result | All sidebar links open their pages; admin-only entries show only for Admin; unknown paths redirect to `/` |
| Pass/fail criteria | No dead links or blank pages |

**Procedure:**

1. Log in as each role and click every sidebar entry.
2. Visit a nonexistent path.

##### Test Case `ST-005` — Customers: create, search, edit, delete

| Field | Details |
|---|---|
| Description | An admin manages customers; search supports wildcards |
| Requirements tested | REQ-005, REQ-003 |
| Preconditions | Admin logged in; no customer named "Mary-Jane Smith-Lee" |
| Inputs / test data | Name `Mary-Jane Smith-Lee`, status preferred, different shipping and billing addresses |
| Tools / environment | Chrome |
| Expected result | Customer saved with both addresses; `Mary*` finds it; missing name or shipping line 1 is rejected; deleting a customer that has an order returns the 409 message |
| Pass/fail criteria | All observations match, with no unhandled errors |

**Procedure:**

1. Add the customer with a Region selected on each address, then confirm the detail page and that the region persists after a reload.
2. Search `Mary*` and `Sm?th*`.
3. Submit the form with a blank name.
4. Delete a customer that has an order (once orders exist) and one that does not.

##### Test Case `ST-006` — Order entry and cancellation

| Field | Details |
|---|---|
| Description | An order is entered with server-side totals, credit-limit checks and stock reservation |
| Requirements tested | REQ-006, REQ-007 |
| Preconditions | Customers of each status; stock on hand |
| Inputs / test data | Multi-line order; tampered `total_amount` of 0.01; order above the customer's credit limit |
| Tools / environment | Chrome, dev tools |
| Expected result | Total is computed on the server and ignores the tampered value; over-limit order is rejected; cancelling restores reserved stock |
| Pass/fail criteria | Totals correct to the cent; committed stock returns to its prior value |

**Procedure:**

1. Create an order and compare the stored total to the line sum plus shipping.
2. Resend with a tampered total.
3. Create an over-limit order.
4. Cancel an unshipped order and check inventory.

> Expected to fail on the current build: the `/api/orders` routes and the order UI are not built (issue #17). Record the failure; do not skip the case.

##### Test Case `ST-007` — Inventory availability

| Field | Details |
|---|---|
| Description | Available stock is distinct from committed stock; planned receipts convert to stock |
| Requirements tested | REQ-007 |
| Preconditions | Item with stock, a reservation and a planned receipt |
| Inputs / test data | On hand 10, committed 4, planned receipt of 12 |
| Tools / environment | Chrome, Docker Compose |
| Expected result | Available = 6; converting the receipt raises on-hand by 12 and writes a ledger row; converting twice is refused |
| Pass/fail criteria | Counts match the ledger |

**Procedure:**

1. Open the inventory view and read the three quantities.
2. Convert the planned receipt.
3. Attempt the conversion again.

##### Test Case `ST-008` — Shipment with boxes, status history and retention

| Field | Details |
|---|---|
| Description | An admin ships an order in boxes; cost comes from the maintained rate; history and retention rules hold |
| Requirements tested | REQ-008, REQ-003 |
| Preconditions | Demo order and shipment from `seed_demo_shipment.py` (order entry is not built); shipping catalogue seeded by `seed_dev.py` |
| Inputs / test data | Two boxes with different methods; a client-supplied cost of 9999.99 |
| Tools / environment | Chrome, dev tools |
| Expected result | Cost equals the rate, not the client value; each status change appears in the activity history; an invalid transition is rejected with the allowed next statuses; a shipping-address change is refused once a shipment exists; a reshipment points back at the original; deleting inside the 30-day retention window is refused; the catalogue can be maintained and an in-use method cannot be deleted (409) |
| Pass/fail criteria | All observations match |

**Procedure:**

1. Create the shipment and inspect cost and history.
2. Change status forward, then try an invalid jump.
3. Edit the customer's shipping address, then their billing address.
4. Create a reshipment from a lost shipment and confirm it points back at the original.
5. Try to delete the shipment inside the retention window.
6. Open Shipping settings (admin) and add, edit and delete an entry; delete a method that a shipment uses and confirm the 409.
7. Open each of the three shipment reports; confirm a reversed date range returns a 400.

##### Test Case `ST-009` — Lost or damaged box raises a ticket

| Field | Details |
|---|---|
| Description | Recording loss or damage stores the problem and opens a linked trouble ticket |
| Requirements tested | REQ-009, REQ-008 |
| Preconditions | Existing shipment with a box |
| Inputs / test data | Problem type damaged, vendor, cost 25.00 |
| Tools / environment | Chrome |
| Expected result | Record saved; a linked ticket exists with a generated ticket number |
| Pass/fail criteria | Both records present and linked |

**Procedure:**

1. Open the shipment, record the damage.
2. Open the linked ticket from the shipment page. [FILL: note whether the Trouble Tickets page also lists it; the notebook still shows ticket management as proposed]

##### Test Case `ST-010` — Administrative metrics and account management

| Field | Details |
|---|---|
| Description | Admin views metrics and manages accounts and the idle timeout |
| Requirements tested | REQ-010 |
| Preconditions | Admin logged in |
| Inputs / test data | None |
| Tools / environment | Chrome |
| Expected result | Metrics and account controls are available to admin only |
| Pass/fail criteria | Features present and role-restricted |

**Procedure:**

1. Look for admin metrics and account management in the app.
2. Confirm a member cannot reach them.

> Expected to fail on the current build: REQ-010 is a later increment and not implemented.

##### Test Case `ST-011` — Validation and error handling

| Field | Details |
|---|---|
| Description | Bad input and failures produce clear errors, never crashes or leaks |
| Requirements tested | REQ-011 |
| Preconditions | Stack running |
| Inputs / test data | Blank/null fields, non-JSON bodies, no token, expired token, unlisted origin; database container stopped |
| Tools / environment | Chrome, dev tools, curl |
| Expected result | 400/401/403 with JSON messages; "Database is unavailable" (503) when Postgres is down; no stack traces; unlisted origins get no CORS header |
| Pass/fail criteria | No 500 from user input; no internal details exposed |

**Procedure:**

1. Submit blank and malformed input to login and customer forms.
2. Call a data endpoint with no token and with a revoked token.
3. Stop the `db` container and reload a data page.

#### Test Case Template

##### Test Case `ST-001` — Test Case Name

| Field | Details |
|---|---|
| Description |  |
| Requirements tested |  |
| Preconditions |  |
| Inputs / test data |  |
| Tools / environment |  |
| Expected result |  |
| Pass/fail criteria |  |

**Procedure:**

1. 
2. 
3. 

#### Test Procedure Review / Inspection Notes *(Optional)*

- 

### 10.c. Test Tool Development *(If Applicable)*

#### Test Tool Design

- **Tool name:** ICE TRACK Schema Verification Harness — `backend/db/verify/verify_c1_schema.sh`
- **Purpose:** Prove that a schema migration applies cleanly on top of the baseline, that the structures the class requirements need actually exist and behave, and that the paired rollback restores the previous schema — without touching the development database and without a Postgres client or a database on the host.
- **Design:** A shell driver plus two SQL assertion files. The driver creates a throwaway database inside the existing Compose `db` container (`ice_track_c1_test`), applies `backend/db/init/*.sql` in order, runs `c1_assertions.sql`, applies the rollback from `backend/db/down/`, runs `c1_rollback_assertions.sql`, then re-applies the forward migration and re-runs the assertions to prove the round trip. The assertions are plain `DO` blocks that `raise exception` with the acceptance criterion named in the message, so a failure is self-describing and the files also run by hand under `psql` with no framework. The script refuses to drop any database whose name does not match `^ice_track_.*_test$`.
- **Inputs/outputs:** Input — the SQL files under `backend/db/init/` and `backend/db/down/`, plus the two assertion files under `backend/db/verify/`. Output — a pass/fail line per acceptance criterion and a non-zero exit on the first failure; the scratch database is always dropped on exit.
- **Implementation environment:** Docker Compose (`postgres:17-alpine`). Every script is piped into the container's `psql` over stdin with `ON_ERROR_STOP=1`, so no host `psql` is needed. The same assertions are reachable from pytest via `backend/tests/test_c1_schema.py`, skipped unless `TEST_DATABASE_URL` points at a throwaway database.
- **Two harnesses:** `verify_c1_schema.sh` covers the C1 schema expansion (IT-007–IT-012) and `verify_c4_schema.sh` covers the C4 shipment migration (IT-013–IT-018). Run both from the repository root with `docker compose up -d db` running (`bash backend/db/verify/verify_c1_schema.sh`, then `bash backend/db/verify/verify_c4_schema.sh`). The README's "Schema changes and migrations" section documents the same commands.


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

#### Build Under Test

- Repository: https://github.com/aacayanan/cookies-n-cream, branch `main` at commit [FILL] (record the hash with `git rev-parse --short HEAD`), tested on [FILL: date].
- The order-logic unit tests (UT-072–UT-080, `test_order_logic_unit.py`) live on branch `17-order-entry-lines-totals-inventory-reservation-status-limits-payment-dates` and count toward `main` only after that pull request is merged. State which build each result applies to.

#### Summary of Testing Conducted

| Test level | Executed | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| Unit (pytest, offline) | [FILL: 218 on `main`; 242 once the order-logic tests are merged] | [FILL] | 0 | Two schema modules skipped (`test_c1_schema.py`, `test_c4_schema.py`) because they need a real Postgres; they pass when run separately |
| Integration (IT-001–IT-018) | 18 | 16 | 2 | IT-005 and IT-006 failed on 10/29 as predicted (defects D-001, D-002); fixed in `61f872e`, live retest pending |
| System (ST-001–ST-011) | 11 | [FILL] | [FILL] | Executed by [FILL: independent test team / team member]; ST-006 and ST-010 expected to fail (features not built) |


#### Executed Tests and Results

| Test ID | Requirement(s) | Execution date | Tester | Build/version | Result | Defect ID | Notes |
|---|---|---|---|---|---|---|---|
| ST-001 | REQ-001, REQ-003 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-002 | REQ-002, REQ-011 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-003 | REQ-003, REQ-011 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-004 | REQ-004 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-005 | REQ-005, REQ-003 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-006 | REQ-006, REQ-007 | [FILL] | [FILL] | [FILL] | [FILL: expected Fail] | D-006 | Order routes and UI not built (issue #17) |
| ST-007 | REQ-007 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-008 | REQ-008, REQ-003 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |
| ST-009 | REQ-009, REQ-008 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] | Ticket creation from loss/damage only |
| ST-010 | REQ-010 | [FILL] | [FILL] | [FILL] | [FILL: expected Fail] | D-007 | Not implemented (later increment) |
| ST-011 | REQ-011 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |  |

#### Defects Found During Actual Testing

| Defect ID | Found by | Description                                                                                                                        | Severity | Status |
|---|---|------------------------------------------------------------------------------------------------------------------------------------|---|---|
| D-001 | IT-005, 10/29/26 | `GET /api/inventory` returned 500: code queried `Inventory`, the table is `inventory_items` (R-005)                                | 3 | Closed 11/22/26 (`61f872e`) |
| D-002 | IT-006, 10/29/26 | Data endpoint accepted requests with no token (R-002)                                                                              | 1 | Closed 11/22/26 (token auth, `61f872e`); role checks closed 12/01/26 (B1) |
| D-003 | C1 verification harness, 12/02/26 | Opening balance written directly to `quantity_on_hand` left ledger and counter disagreeing                                         | 2 | Closed 12/02/26 |
| D-004 | C1 verification harness, 12/02/26 | Deactivation check made the rollback-then-re-apply round trip fail                                                                 | 3 | Closed 12/02/26 |
| D-005 | Code review, 12/02/26 | `order_logic.py`: no cap on reservation restore, invalid action ignored before shipment, `"paid"` alone treated as shipped (R-012) | 3 | Open |
| D-006 | `test_order_logic.py` / ST-006, 12/02/26 | `/api/orders` create, modify and cancel routes not implemented; route-level order tests fail (issue #17, R-010)                    | 1 | Open |
| D-007 | ST-010 | Administrative metrics and account management not implemented (REQ-010)                                                            | 3 | Open (later increment) |
| [FILL] | ST-xxx | Any new defect found in system testing                                                                                             | [FILL] | [FILL] |

#### Defect Discovery Profile

| Reporting period | New defects | Severity 1 | Severity 2 | Severity 3 | Severity 4 | Cumulative defects |
|---|---:|---:|---:|---:|---:|---:|
| 10/29/26 | 2 | 1 | 0 | 1 | 0 | 2 |
| 11/01–11/30/26 | 0 | 0 | 0 | 0 | 0 | 2 |
| 12/01–12/02/26 | 5 | 1 | 1 | 3 | 0 | 7 |
| [FILL: system test period] | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] 
#### Defect Closure Profile

| Reporting period | Defects opened | Defects closed | Remaining open | Reopened | Average closure time |
|---|---:|---:|---:|---:|---:|
| Reporting period | Defects opened | Defects closed | Remaining open | Reopened | Average closure time |
|---|---:|---:|---:|---:|---|
| 10/29/26 | 2 | 0 | 2 | 0 | n/a |
| 11/01–11/30/26 | 0 | 2 (D-001, D-002) | 0 | 0 | 24 days |
| 12/01–12/02/26 | 5 | 2 (D-003, D-004) | 3 (D-005, D-006, D-007) | 0 | 0 days |
| [FILL: system test period] | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] 
---

### 10.e. Test Findings and Test Team Recommendations

**Overall result:** [FILL: one sentence once system tests are run. Suggested if results match expectations: "Authentication, roles, customers and shipments pass testing; the order workflow is not built, so the system is not ready for release as a complete business application."]

#### Findings

- Authentication, invitations, role-based access, customers and shipments are implemented and pass offline unit tests and the real-database integration checks.
- Both defects found by the first integration run (a table-name mismatch and unauthenticated data endpoints) were reproduced, fixed and covered by unit tests. A live retest against the database is still owed.
- The schema verification harness caught two real defects during development, before any user could hit them.
- The order module (REQ-006) has unit-tested business logic (`order_logic.py`, UT-072–UT-080, pending merge) but the only order route is the read-only `GET /api/orders`, so a user cannot enter, modify or cancel an order. Shipment testing therefore relies on the demo order from `seed_demo_shipment.py`.
- Inventory is readable, but stock reservation on order entry depends on the missing order routes. Reservation consumption on shipment and ORD-014 shipping billing exist only as tested logic.
- Trouble tickets exist only as records raised by a shipment loss/damage event; there is no ticket-management feature (REQ-009 partial).
- Administrative metrics and account management (REQ-010) are not implemented.

#### Priority 1 Defects and Other Release Blockers

| ID | Issue | Why it blocks release |
|---|---|---|
| D-006 | No order entry API or UI (REQ-006, issue #17); `GET /api/orders` is read-only, with no create, modify or cancel route | Order entry is the system's central workflow; inventory reservation, shipment consumption and billing all depend on it |
| R-010 | Reservation consumption and ORD-014 billing not wired into any route | Order totals, shipping charges and committed stock cannot be trusted until they are |
| [FILL] | Any severity 1 defect found in system test | [FILL] |

Open but not blocking: R-003 (session token kept in `localStorage`, hardening deferred), D-005 (three `order_logic.py` behaviors to decide), D-007 (REQ-010 not built), R-011 (interim rules in DEC-021/DEC-022 standing in for open decisions DEC-007/009/010/011).

#### Recommendation

**[FILL: Do not release / Release with known limitations].** Based on the evidence above, the test team recommends **not releasing the system as complete** until D-006 and R-010 are closed and ST-006 and ST-007 pass on a retest. The authentication, customer and shipment features could be released as a limited first increment only if the stakeholder explicitly accepts that orders cannot be entered.

#### Next Steps (priority order)

1. Build the order routes and UI using `order_logic.py`, wiring reservation consumption and ORD-014 billing.
2. Retest ST-006 and ST-007, then run the full pytest suite and the schema harnesses.
3. Retest IT-005 and IT-006 against the live database.
4. Decide the three open `order_logic.py` behaviors (D-005) and record the decision.

## 11. Team Timesheets

> [!warning] Living Section
> Update this section in every deliverable.


# Project Timesheet

## Activity Log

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
| 12/01 | Aaron | 1.3 / 1.4 | Migrated the backend off Supabase onto locally-hosted Postgres (self-managed bcrypt auth, session tokens, psycopg data layer, Docker Compose db service, schema port, test-suite rewrite, PRs #24/#25) and implemented the A2 session lifecycle (idle timeout, server-side logout, cross-tab sync, countdown badge); updated README, CLAUDE.md, DECISIONS.md, and this notebook | 3 | GitHub commits `1d7dde1`, `fc4d421`, `4abe807`, `3199cc2` — PRs #24, #25 |
| 12/01 | Aaron | 1.4 | Implemented ticket B1 — role-based access control: org-based DEC-002 revision (organizations/invitations tables, org_id tenancy), per-request profile checks in `login_required` with deny-by-default 403s, `require_role` decorator, invitation flow replacing signup (410, hashed single-use tokens, accept endpoint, dev seed), frontend role-aware UI (`/accept-invite`, admin Invitations page, hidden nav), and the RBAC/invitation pytest coverage (71 passing); verified end-to-end in Docker; updated CLAUDE.md, DECISIONS.md, README, and this notebook | 3 | GitHub — PR (B1: feature/b1-rbac-orgs) |
| 12/02 | Aaron | 1.5 | Implemented ticket C1 — schema expansion: customer status and separate shipping/billing addresses, admin-maintained flavor and container-size reference lists, available-vs-committed stock, the append-only inventory movement ledger with dispositions, and the planned-receipts schedule; established the forward-migration/rollback convention, built the DB-backed migration verification harness, and recorded the model in DEC-018/019 and §7.b | 2 | GitHub PR #31 — `backend/db/init/02_20261202_c1_schema_expansion.sql`, `backend/db/down/`, `backend/db/verify/` |
| 12/02 | Aaron | 1.5 | Implemented ticket C2 — Customers module end-to-end: org-scoped CRUD API (`/api/customers` list/detail/create/update/delete) with admin-only writes, nested shipping/billing addresses, required-field + status/email validation, and DEC-020 wildcard search (`*`/`?` → bound ILIKE across name/email/phone); wired the existing mock Customers/New/Detail pages to the API with member-safe controls, removed the placeholder data module, added the status help text, and added pytest coverage (UT-024–UT-029; 105 passed offline); recorded DEC-020 and updated this notebook | 5 | GitHub PR #32 — `backend/app.py`, `backend/tests/test_customers*.py`, `frontend/src/lib/customers-api.js`, `frontend/src/pages/Customer*.jsx` |
| **Total** | | | | **48** | |

## Hours by Team Member

| Team member | Current period | Cumulative hours |
|---|---------------:|-----------------:|
| Aaron Cayanan |             20 |               24 |
| Marcos Munez |              7 |                8 |
| Patricia Alfonso |              9 |               16 |
| Matthew Guiao |              0 |                1 |
| Alex Ivaniuk |              3 |                4 |
| Nicolas Reyasbautista |              1 |                4 |
| **Total** |         **35** |           **48** |


---

## Optional-Item Tracker

> [!tip] Grade Target
> At least **five optional items** from Sections 7, 8, and 10 are expected for an overall teamwork grade of A.

| Optional item | Included? | Location / link |
|---|:---:|---|
| 7.g. Top-level design review notes | ☐ |  |
| 7.g. Detailed design review notes | ☐ |  |
| 8.a. Code review notes | ☐ |  |
| 8.c. Unit test review notes | ☐ |  |
| 8.f. Integration test review notes | ☐ |  |
| 10.a. Test plan review notes | ☐ |  |
| 10.b. Test procedure review/inspection notes | ☐ |  |
| 10.c. Test tool design review/inspection notes | ☐ |  |

**Optional items completed:** 0 / 5 minimum

---

## Appendix / Supporting Artifacts

- [[Requirements Traceability Matrix]]
- [[Project Schedule]]
- [[Risk Register]]
- [[Decision Log]]
- [[Meeting Notes]]
- [[References]]
