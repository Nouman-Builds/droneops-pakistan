# Software Requirements Specification (SRS)

## Intelligent Drone Mission Planning and Execution Management System for the Pakistani Context

**Product name:** DroneOps Pakistan
**Course context:** Software Construction and Development (SCD) and Software Quality Engineering (SQE) labs
**Group 9:** Abdul Hadi (frontend / UI-UX) · Nouman Arshad (backend / database / architecture) · Hassan Irfan (simulation / testing / SQE)
**SQE assessment:** 11–17 January 2027
**Document status:** Describes the implemented system as verified on the team laptop on 2026-12-23 (77 backend tests passed, 91% coverage). Where something is configured but not verified, this document says so explicitly.

---

## 1. Introduction

### 1.1 Purpose

This SRS defines the functional and non-functional requirements of DroneOps Pakistan, a web application for planning, validating, assigning, simulating, and analysing **civilian** drone missions in a Pakistani context — for example flood/disaster assessment, agriculture survey, infrastructure inspection, environmental monitoring, and search-and-rescue *assessment simulation*.

It is the requirements baseline for the SCD design document (`DESIGN.md`), the user manual (`USER-MANUAL.md`), and the SQE test evidence (`docs/sqe/`). Each functional requirement carries a stable ID (for example `REQ-MISS-03`) so test cases in the Quality Center and the SQE report can trace back to it.

### 1.2 Scope

The system **does**:

- Manage a drone fleet (records, status, battery, maintenance history).
- Create missions in five civilian categories (`agriculture`, `flood_assessment`, `infrastructure_inspection`, `environmental_monitoring`, `search_and_rescue`) and move them through a controlled lifecycle.
- Plan routes on a map with unlimited waypoints and compute distance, duration, and battery feasibility with explained GO / NO-GO verdicts.
- Recommend a drone for a mission using transparent **rule-based scoring** (not AI / machine learning — see §1.4).
- Run a dynamic Scenario Lab: user-entered assessment locations and parameters are analysed against the current fleet, with rerun history preserved.
- Simulate mission execution in 2D (start / pause / resume / complete / abort) with progress and battery telemetry.
- Present a live dashboard, filtered analytics, and a PDF report, all computed from database records.
- Provide a Quality Center holding test cases, recorded test runs, defects, and quality metrics.
- Enforce login and role-based access control (Admin / Planner / Operator) on the backend.

The system **does not**:

- Control real drones or any flight hardware. There is no telemetry link, no MAVLink, no autopilot integration.
- Support weapons, targeting, surveillance of people, or any military function. It is civilian and simulation-only by design.
- Use artificial intelligence. The recommendation engine is a documented weighted rule set.
- Claim real-world flight accuracy. Distance/battery figures are a stated simulation model (§3.4), not flight certification data.

### 1.3 Intended audience

The SCD/SQE instructors and assessors, the three Group 9 members, and future maintainers of the codebase.

### 1.4 Definitions

| Term | Meaning |
|---|---|
| Mission | A planned civilian task (category, priority, altitude, speed, battery reserve, optional schedule window) with an ordered waypoint route. |
| Waypoint | One latitude/longitude point on a mission route, ordered by `sequence`. |
| Feasibility (GO / NO-GO) | Whether a route can be flown by a given drone under the battery model while keeping the mission's reserve. |
| Battery reserve | Percentage of battery that must remain unused after the mission (0–90%). |
| Effective endurance | `max_flight_minutes × battery_health / 100` — rated endurance scaled by battery health. |
| Rule-based recommendation | Deterministic scoring with published weights (55/20/25). No learning, no model training. |
| Scenario | A user-defined set of assessment locations plus parameters, analysed as a what-if against the fleet. |
| Execution | One simulated run of a mission (running / paused / completed / aborted). |
| Soft delete / deactivate | Marking a record inactive (`is_active = false`) instead of removing it, so history survives. |
| Blocked (test) | A test run that could not be executed; reported separately from pass/fail. |
| RBAC | Role-based access control, enforced by backend dependencies on every protected route. |
| JWT | JSON Web Token (HS256) issued at login and sent as a Bearer token. |

### 1.5 References

- `docs/PHASE-0-ARCHITECTURE.md` — Phase 0 analysis and architecture.
- `docs/DEVELOPMENT_CHECKLIST.md` — step-by-step build and testing log.
- `docs/scd/DESIGN.md` — design document companion to this SRS.
- `docs/sqe/TEST-REPORT.md`, `docs/sqe/DEFECT-REGISTER.md` — SQE evidence.
- Source of truth for behaviour: `backend/app/models/core.py`, `backend/app/api/routes/`, `backend/app/services/`.

---

## 2. Overall Description

### 2.1 Product perspective

DroneOps Pakistan is a three-tier modular monolith (see `DESIGN.md`):

- **Presentation:** React + Vite + Tailwind CSS, Leaflet/OpenStreetMap for maps, Recharts for charts. Dev server on port 5173, proxying `/api` to the backend.
- **Application:** FastAPI (Python) REST API on port 8000, with thin routes, a service layer holding business logic, and Pydantic schemas validating every request. Interactive API documentation is served at `/docs` (Swagger UI).
- **Data:** SQLAlchemy ORM over a relational database with 17 tables. **SQLite is the verified local configuration** (used on the team laptop). A PostgreSQL 16 Docker Compose configuration is included and ready, but has **not** been verified on the team laptop. Alembic migrations are **not implemented**; tables are created with `create_all` plus a small additive-column helper for pre-existing databases.

All operational data (drones, missions, waypoints, scenarios, test records, …) lives in the database. Seed data (demo users, four demo drones, real QA history) is inserted as ordinary editable records, never hard-coded into responses.

### 2.2 User classes and roles

| Role | Who they represent | Capabilities (backend-enforced) |
|---|---|---|
| **Admin** | Fleet / system administrator | Everything: user management, fleet writes (create/update/deactivate/maintenance), mission/planner/scenario writes, simulator control, Quality Center writes, all reads. |
| **Planner** | Mission planner | Mission, planner, and scenario writes; user directory (to pick operators); simulator control; Quality Center writes; all reads. Cannot manage users or write fleet records. |
| **Operator** | Drone operator | Reads fleet, missions, planner, scenarios, analytics, quality data; runs recommendations; controls the simulator. Cannot create/edit missions, fleet, scenarios, or quality records. |

Reads are available to every authenticated role unless stated otherwise (the user list is Admin-only; the minimal user directory is Admin/Planner).

### 2.3 Operating environment

- A single laptop/PC running both servers locally (the verified demo setup), modern web browser.
- Backend: Python with FastAPI, Uvicorn, SQLAlchemy, Pydantic, ReportLab (PDF). Frontend: Node.js with Vite.
- Map tiles (OpenStreetMap via Leaflet) need internet access; without it the map background is blank but manual coordinate entry and all calculations still work.
- No cloud deployment is claimed; the system is demonstrated locally.

### 2.4 Design and implementation constraints

- Civilian, simulation-only scope (§1.2) is a hard constraint, not a missing feature.
- Recommendation must be explainable rule-based scoring; it must never be presented as AI.
- Business rules must hold even if a client bypasses the UI: validation in Pydantic schemas, constraints in the database, authorisation in backend dependencies.
- Historical records (executions, scenario results, audit logs, mission events) are preserved; drones/users are deactivated rather than hard-deleted.
- Built by a three-student team in roughly four weeks; a modular monolith was chosen over microservices for build/test/demo speed.

### 2.5 Assumptions and dependencies

- One organisation, one fleet; no multi-tenancy.
- Battery model assumption: consumption is linear in flight time against effective endurance. Wind, payload drag, climb, and weather are not modelled.
- Distance assumption: haversine great-circle distance between consecutive waypoints (Earth radius 6371 km), optionally plus the return leg to the first waypoint.
- A mission's scheduled window is a **booking window only**. The clock never auto-completes a mission; completion is confirmed by the operator, or by the simulator when the simulated route finishes (design decision, 2026-12-19).
- Demo accounts are seeded for assessment and are editable records; they are not production credentials.

---

## 3. Functional Requirements

Conventions: "shall" = required behaviour. Every requirement maps to a module and is implemented in the named backend area; the frontend exposes it through the corresponding page. Error behaviour: unauthenticated → `401`, wrong role → `403`, invalid input → `422` (schema) or `400/409` with an explanatory message (business rule), missing record → `404`.

### 3.1 Authentication and Users — module: Auth (`api/routes/auth.py`, `services/auth_service.py`)

| ID | Requirement |
|---|---|
| REQ-AUTH-01 | The system shall authenticate a user by email + password (`POST /api/auth/login`) and, on success, issue a signed JWT (HS256, subject = user id, role claim, expiry from settings, default 480 minutes). Wrong credentials or an inactive account shall return `401` with a generic "Invalid email or password" message. `GET /api/auth/me` shall return the current user for a valid token. A login shall be recorded in the audit log. |
| REQ-AUTH-02 | The system shall enforce role-based access control **on the backend** for every protected route: no/invalid/expired token or inactive user → `401`; authenticated user with an insufficient role → `403`. Hiding a button in the UI shall never be the only protection. |
| REQ-AUTH-03 | An Admin shall be able to list all users, create a user (name, unique email, password, role), and update a user (including role and active flag) via `/api/users`. Duplicate email shall be rejected (`409`). Admins and Planners shall be able to read a minimal directory of active users (`GET /api/users/directory`) so an operator can be selected for assignment; Operators shall not. |
| REQ-AUTH-04 | Passwords shall never be stored in plain text: they shall be hashed with PBKDF2-HMAC-SHA256, a per-password random salt, and 260,000 iterations, and verified with a constant-time comparison. New passwords shall be validated to 8–128 characters; names to 2–120 characters; emails shall be unique and stored lower-cased. |

### 3.2 Fleet — module: Fleet (`api/routes/fleet.py`, `services/fleet_service.py`)

| ID | Requirement |
|---|---|
| REQ-FLEET-01 | Authenticated users shall be able to list and view drones with text search (code/name/model) and status filter, optionally including inactive drones. An Admin shall be able to create and update drones (code, name, model, battery %, battery health %, max flight minutes, payload capacity kg, status). |
| REQ-FLEET-02 | An Admin shall be able to add maintenance records to a drone (description, performed date, optional next-due date), which updates the drone's last-maintenance date; all authenticated users shall be able to list a drone's maintenance history, newest first. |
| REQ-FLEET-03 | Deleting a drone shall soft-deactivate it (`is_active = false`, status `inactive`) rather than removing the row, so missions, assignments, executions, and audit history that reference it remain intact. Deactivated drones shall be excluded from the default list and from assignment/recommendation. |
| REQ-FLEET-04 | Drone data shall be bounded at both schema and database level: battery and health 0–100, max flight minutes > 0 (schema ≤ 600), payload ≥ 0 (schema ≤ 100 kg). The drone `code` shall be unique (stored upper-case); creating a duplicate code shall be rejected with an explanatory error. |

### 3.3 Missions — module: Missions (`api/routes/missions.py`, `services/mission_service.py`)

| ID | Requirement |
|---|---|
| REQ-MISS-01 | Admins/Planners shall be able to create, edit, and duplicate missions (title, one of the five civilian categories, description, priority low/normal/high/critical, altitude, speed, battery reserve, optional schedule window). Duplication shall copy the mission fields and its waypoints into a new `created` mission titled "… (copy)" without copying assignment or schedule. All authenticated users shall be able to list missions with search (title/description) and status/category filters, and view one mission including its assigned drone/operator and waypoint count. Running/completed/failed/cancelled missions shall not be editable. |
| REQ-MISS-02 | Mission status shall follow a strict lifecycle state machine: `created → validated → assigned → scheduled → running → completed/failed`, with `cancelled` reachable from created/validated/assigned/scheduled. `completed`, `failed`, and `cancelled` are final. Any other transition shall be rejected with a message naming the allowed transitions. Scheduling shall require a scheduled start time. |
| REQ-MISS-03 | A drone (and optionally an operator) shall be assignable only to a `validated` (or already `assigned`, for reassignment) mission, and only if the drone is active and its status is exactly `available` — in-mission, maintenance, and inactive drones shall be rejected with the reason. Assignment shall also be rejected if the same drone already has an assigned/scheduled/running mission whose scheduled window overlaps this mission's window. Successful assignment moves the mission to `assigned`. |
| REQ-MISS-04 | Drone fleet status shall stay synchronised with mission execution: starting (transition to `running`, directly or via the simulator) sets the assigned drone to `in_mission` and shall be refused if that drone is in maintenance/inactive; completing or failing returns an `in_mission` drone to `available` without overriding a manual maintenance/inactive state. |
| REQ-MISS-05 | Every mission create/update/duplicate/assign/transition (and simulator event) shall append a timestamped mission event readable via `GET /api/missions/{id}/events`, and a corresponding audit-log entry naming the acting user, action, entity, and details. |
| REQ-MISS-06 | If both schedule bounds are set, scheduled end shall be after scheduled start, on create and on update. The window is a booking window only: reaching the scheduled end time shall **not** auto-complete the mission; completion requires operator confirmation or simulator route completion. |

### 3.4 Mission Planner — module: Planner (`api/routes/planner.py`, `services/planner_service.py`)

| ID | Requirement |
|---|---|
| REQ-PLAN-01 | Admins/Planners shall be able to add an unlimited number of waypoints to a mission (map click or manual latitude/longitude entry), edit a waypoint, delete a waypoint (remaining sequences renumbered), and reorder waypoints by submitting the exact ordered ID list. Coordinates shall be validated: latitude −90…90, longitude −180…180. |
| REQ-PLAN-02 | The system shall compute route distance as the sum of haversine great-circle legs between consecutive waypoints (Earth radius 6371 km), plus the return leg to the first waypoint when "return to start" is on, and duration as `distance / mission speed`. Per-leg distances shall be returned. |
| REQ-PLAN-03 | The system shall compute battery feasibility for a selected or assigned drone: effective endurance = `max_flight_minutes × battery_health/100`; required battery % = `duration / effective endurance × 100`. The verdict shall be GO only when there are ≥ 2 waypoints, a drone is known, required % ≤ current battery − reserve, and duration ≤ effective endurance. Every NO-GO shall carry human-readable reasons with the actual numbers; the response shall include distance, duration, required/remaining battery, reserve, and an explanation sentence. |
| REQ-PLAN-04 | Calculating a plan for a drone that is not `available` (e.g. in mission or maintenance) shall still return the what-if numbers but shall include an explicit warning that it is a what-if calculation only and the drone cannot be assigned until available. |

### 3.5 Recommendation — module: Recommendation (`api/routes/recommendation.py`, `services/recommendation_service.py`)

| ID | Requirement |
|---|---|
| REQ-REC-01 | For a mission, the system shall evaluate every drone in the fleet and rank eligible drones by a transparent rule-based score out of 100: **55% battery safety margin** (remaining battery above reserve, normalised), **20% battery health**, **25% endurance headroom** (unused effective endurance). Score components, strengths, and a summary naming the best drone shall be returned. Ordering shall be deterministic: eligible first by score descending, then rejected by code. This is rule-based scoring, not AI, and shall be labelled as such. |
| REQ-REC-02 | A drone failing any hard gate shall be rejected (never ranked) with explicit reasons: route has < 2 waypoints; drone inactive or not `available`; no usable endurance; flight time exceeds effective endurance; required battery exceeds battery − reserve; payload capacity below the required payload (when given); overlapping booking in the mission window; maintenance overdue (latest next-due date in the past). Non-blocking warnings (maintenance due within 7 days, battery health < 70%) shall be reported separately from rejection reasons. |

### 3.6 Scenario Lab — module: Scenarios (`api/routes/scenarios.py`, `services/scenario_service.py`)

| ID | Requirement |
|---|---|
| REQ-SCEN-01 | Admins/Planners shall be able to create, edit, and delete scenarios (title, description, category), manage their assessment locations (name, coordinates, priority, on-site estimated duration), and set analysis parameters (battery reserve, required payload, speed, altitude, optional base name/coordinates, notes). Nothing about a scenario shall be hard-coded: an instructor can enter a brand-new problem at demo time. |
| REQ-SCEN-02 | Analysis shall serve locations in priority order (critical → high → normal → low). Each location is modelled as base → location → base round trip (first location acts as base if no base is set) plus on-site duration, evaluated with the same hard gates and 55/20/25 scoring as REQ-REC-01/02. A drone assigned to one location in a run shall not be reused for another location in the same run (no double assignment). Each location result shall state the chosen drone or why none was feasible. Analysis is a what-if: it shall not change drone/mission status or create real assignments. |
| REQ-SCEN-03 | Every analysis run shall be preserved as a result record with one assignment record per location (feasible flag, explanation, estimated battery use), so rerunning after changing data keeps the full history for comparison (`GET /api/scenarios/{id}/results`). |

### 3.7 Simulator — module: Simulator (`api/routes/simulator.py`, `services/simulator_service.py`)

| ID | Requirement |
|---|---|
| REQ-SIM-01 | A simulation shall start only when all guards pass: mission is `scheduled`, an assigned drone exists and is still `available`, the route has ≥ 2 waypoints, and the planner verdict is GO. Each refusal shall return the specific reason(s). Only one active (running/paused) simulation per mission shall exist. On start, an execution record is created, the mission moves to `running`, and the drone to `in_mission`. |
| REQ-SIM-02 | The frontend animates the drone along the route and reports progress (percent, current waypoint index, battery remaining); the backend shall validate it (progress never goes backwards, waypoint index within the route, no progress while paused) and remain the source of truth for mission/drone state. Pause shall be allowed only from running, resume only from paused. |
| REQ-SIM-03 | Completing a simulation (route finished) shall mark the execution completed, move the mission `running → completed`, return the drone to `available`, and set the drone's battery to the simulated remaining charge (clamped 0–100). Aborting shall mark the execution aborted, move the mission `running → failed` (there is no running → scheduled path; duplicate the mission to retry), return the drone to `available` with battery at the abort point, and record the reason. Both shall write mission events and audit entries. |
| REQ-SIM-04 | Simulator state shall be readable by any authenticated user; start/progress/pause/resume/complete/abort shall require an authenticated Admin, Planner, or Operator (i.e. login is mandatory — anonymous control shall return `401`). |

### 3.8 Dashboard, Analytics, Reports — module: Analytics (`api/routes/analytics.py`, `services/analytics_service.py`)

| ID | Requirement |
|---|---|
| REQ-ANLY-01 | The dashboard shall show live KPIs computed from current records: fleet counts by status, mission counts by status, completion % = `completed / (completed + failed) × 100` over finished missions, fleet utilisation % = `in_mission / active drones × 100`, recent missions, and alerts — low battery (active drone < 25%) and maintenance (drone in maintenance, or a next-due date in the past). Adding a record shall move the numbers; nothing is hard-coded. |
| REQ-ANLY-02 | Filtered analytics shall accept date-from/date-to, drone, category, and status filters and return breakdowns (by status/category, per-drone figures, maintenance figures, average battery/duration with named source and sample count) computed only from matching records, for charting in the UI. |
| REQ-ANLY-03 | The system shall generate a real PDF report (ReportLab, A4) from the same filtered records — summary figures plus a mission table (latest 50) — downloadable from the Analytics page. An empty filter result shall produce a valid PDF stating no missions match, not an error. |

### 3.9 Quality Center — module: Quality (`api/routes/quality.py`, `services/quality_service.py`)

| ID | Requirement |
|---|---|
| REQ-QA-01 | Admins/Planners shall be able to create, edit, and delete test cases (unique code, title, module, requirement reference, preconditions, steps, expected result, priority) with source clearly separated as `manual` or `automated`. All authenticated users shall be able to list/filter them (by source/module) with run counts. |
| REQ-QA-02 | Recording a run against a test case shall store status (`passed` / `failed` / `blocked`), actual result, executor, and timestamp, and update the case's current status. A manual verdict shall only ever be recorded by a person who performed it — the system shall not auto-record manual results. Pass rate = `passed / (passed + failed)`; blocked runs are counted and reported separately because a blocked test was not executed. |
| REQ-QA-03 | Defects shall be managed through a lifecycle `open → fixed → closed`, with `reopened` possible; each defect carries unique code, title, description, severity (critical/major/minor/trivial), optional linked test case, found-in, root cause, and fix. Moving to fixed/closed shall stamp the resolution time; reopening shall clear it. |
| REQ-QA-04 | Quality metrics shall report, overall and split by manual/automated source: test-case counts by status, run counts and pass rate, defect counts by status/severity, open critical/major count, defect closure rate = `closed / total`, and requirement coverage = share of test cases carrying a requirement reference plus the distinct references covered (no invented denominator). |
| REQ-QA-05 | On startup the system shall idempotently seed real QA history only — the six defects from `docs/sqe/DEFECT-REGISTER.md` and recorded automated suite results from actual runs — so the Quality Center is truthful on first open and reseeding never duplicates records. No per-test results shall be invented. |

### 3.10 System-wide — module: System

| ID | Requirement |
|---|---|
| REQ-SYS-01 | The system shall be fully database-driven: every operational figure, list, and verdict shall be computed from stored records. Seed/demo data shall exist only as ordinary editable database records. Changing data through the UI/API shall be reflected everywhere (dashboard, analytics, recommendation, scenario analysis) without code changes. |
| REQ-SYS-02 | Security baseline: all non-login API routes require a valid JWT (`401` otherwise), role checks return `403`, passwords are PBKDF2-hashed (REQ-AUTH-04), all queries go through the SQLAlchemy ORM with bound parameters (injection-safe; search strings are data, not SQL), and CORS is restricted to the configured frontend origins. |
| REQ-SYS-03 | Performance smoke bound: core list/dashboard/analytics endpoints shall respond within the smoke-test bounds exercised by the Step 10 performance tests on a laptop-scale dataset (tens to hundreds of records). This is a smoke bound for the demo scale, not a production load guarantee. |
| REQ-SYS-04 | The modules shall work as one integrated journey: login → create drone/mission → add waypoints → plan (GO) → recommend → assign → schedule → simulate to completion → dashboard/analytics/PDF reflect the result → quality records trace it. This journey is covered by integration tests. |
| REQ-SYS-05 | `GET /api/health` shall return service status without authentication, and interactive API documentation (Swagger UI at `/docs`, OpenAPI schema) shall be available for every route. |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement (measurable) | Evidence / status |
|---|---|---|---|
| NFR-01 | Security | 100% of protected routes reject missing/invalid/expired tokens with `401` and insufficient roles with `403`; passwords stored only as PBKDF2-HMAC-SHA256 (260k iterations, random salt); no plain-text password in DB, logs, or API responses. | Security tests in the 77-test suite (Step 10: 8 security tests) passed 2026-12-23. |
| NFR-02 | Security | Search/filter inputs containing SQL metacharacters (e.g. `' OR 1=1 --`) shall be treated as literal text and return no unauthorised data (ORM bound parameters). | Covered by Step 10 security tests. |
| NFR-03 | Usability | Every verdict (feasibility, recommendation, scenario) shall explain itself in plain language with the actual numbers, so a non-expert operator can act on it without reading code. | Implemented in planner/recommendation/scenario responses; verified in demo screenshots (`docs/sqe/evidence/`). |
| NFR-04 | Usability | The UI shall present loading, empty, and error states rather than blank screens, and a stale-version check shall be possible at a glance (version badge + hard refresh) during demos. | Frontend pages implement these states; troubleshooting in `USER-MANUAL.md`. |
| NFR-05 | Performance | Dashboard, list, and analytics endpoints shall complete within the Step 10 performance-smoke bounds on laptop hardware with demo-scale data. | 2 performance smoke tests passed 2026-12-23; not a load test. |
| NFR-06 | Reliability | Invalid data shall be impossible to persist through any client: schema bounds plus DB check constraints (battery/health 0–100, coordinates in range, reserve 0–90, positive altitude/speed/endurance) and unique constraints (drone code, user email, test-case/defect codes). | Boundary tests (9 in Step 10) passed; constraints in `models/core.py`. |
| NFR-07 | Reliability | State-changing operations shall be transactional (commit or roll back as a unit) and shall write audit/event records in the same transaction, so history never claims something that did not happen. | Service-layer pattern throughout; integration tests passed. |
| NFR-08 | Maintainability | Business logic shall live in the service layer with thin routes, so rules are unit-testable without HTTP. Backend test coverage target ≥ 80%. | Achieved 91% coverage, 77 tests passed on the team laptop, 2026-12-23. |
| NFR-09 | Maintainability | Requirements, design, user manual, and SQE evidence shall be separate documents with traceable IDs (this SRS ↔ Quality Center requirement refs ↔ defect register). | `docs/scd/`, `docs/sqe/`. |
| NFR-10 | Portability | The system shall run on a student Windows laptop with only Python + Node.js installed (SQLite, no Docker required), started with documented VS Code terminal commands. | Verified repeatedly on the team laptop (Steps 0–10). |
| NFR-11 | Portability | The same codebase shall be configurable for PostgreSQL 16 via `DATABASE_URL` / Docker Compose without code changes. | **Configured, not verified** on the team laptop — stated honestly; SQLite is the verified path. |
| NFR-12 | Honesty / integrity | No fabricated data or results: seeded QA records are real history, manual test verdicts are human-recorded, recommendation is labelled rule-based (not AI), and unverified items (PostgreSQL, Alembic, Playwright E2E execution, CI run) are labelled unverified wherever mentioned. | Project rule since Phase 0; see §5. |

---

## 5. Constraints, Assumptions, and Limitations (honest list)

**Implemented and verified (team laptop, 2026-12-23):** all functional requirements above; 77 backend tests passed at 91% coverage; frontend builds and runs against the API; PDF generation; simulator completion updating drone battery (observed 90% → 35% matching the planner prediction in Step 7).

**Configured but NOT verified:**

- PostgreSQL 16 via Docker Compose — config ready, not run on the team laptop. SQLite is the verified database.
- GitHub Actions CI workflow file — prepared, not run.
- Playwright E2E tests — prepared, not executed. A Postman collection (44 requests) is provided for manual API checks.

**Not implemented:**

- Alembic migrations (tables via `create_all` + additive-column helper; schema changes to existing tables beyond added columns need manual handling).
- Real drone control/telemetry, weather/wind modelling, 3D simulator in the product (an earlier 3D prototype exists as a separate asset), notifications, cloud deployment, Urdu UI, password-reset flow, refresh tokens (JWT simply expires; log in again).
- A dedicated user-management page in the frontend — user administration is available through the API (`/api/users`, Swagger UI at `/docs`); the UI uses the directory only for operator selection.

**Model limitations:** linear battery consumption, constant mission speed, great-circle distance, no wind/payload/altitude effects on consumption. Figures are for planning education and simulation, not flight safety decisions.

**Scale assumption:** single organisation, laptop-scale data. No pagination strategy, caching, or horizontal scaling is claimed.

---

## 6. Traceability Summary

| Module | Requirement IDs | Primary pages | Test evidence |
|---|---|---|---|
| Auth & users | REQ-AUTH-01…04 | Login | auth/RBAC + security tests |
| Fleet | REQ-FLEET-01…04 | Fleet | fleet CRUD/validation/RBAC tests |
| Missions | REQ-MISS-01…06 | Missions | lifecycle/assign/overlap tests |
| Planner | REQ-PLAN-01…04 | Mission Planner | waypoint/haversine/feasibility tests |
| Recommendation | REQ-REC-01…02 | Planner (recommendation panel) | ranking/rejection tests |
| Scenario Lab | REQ-SCEN-01…03 | Scenario Lab | CRUD/no-double-assignment/history tests |
| Simulator | REQ-SIM-01…04 | Simulator | start-guard/complete/abort tests |
| Analytics | REQ-ANLY-01…03 | Dashboard, Analytics | exact-count/filter/PDF tests |
| Quality Center | REQ-QA-01…05 | Quality Center | metrics/seed-idempotency tests |
| System | REQ-SYS-01…05 | All | boundary/security/integration/performance tests |

Full test history: `docs/DEVELOPMENT_CHECKLIST.md` (testing log) and `docs/sqe/TEST-REPORT.md`.
