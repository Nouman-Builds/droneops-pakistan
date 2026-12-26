# Software Design Document (SDD)

## Intelligent Drone Mission Planning and Execution Management System for the Pakistani Context

**Product name:** DroneOps Pakistan
**Group 9:** Abdul Hadi (frontend / UI-UX) · Nouman Arshad (backend / database / architecture) · Hassan Irfan (simulation / testing / SQE)
**Courses:** SCD + SQE labs · SQE assessment 11–17 January 2027
**Companion documents:** `SRS.md` (requirements, REQ-*/NFR-* IDs), `USER-MANUAL.md`, `../PHASE-0-ARCHITECTURE.md`, `../sqe/TEST-REPORT.md`

This document describes the design **as implemented**. Honest status notes: SQLite is the verified database on the team laptop; PostgreSQL 16 Docker configuration is ready but not verified there; Alembic migrations are not implemented; the recommendation engine is rule-based, not AI; the system is civilian and simulation-only (no real flight control, no weapons/targeting).

---

## 1. Architecture Overview

### 1.1 Style: three-tier modular monolith

DroneOps Pakistan is a **modular monolith** in three tiers. One deployable FastAPI backend contains nine cleanly separated modules; a React single-page app is the presentation tier; a relational database (17 tables) is the data tier. Microservices were deliberately rejected: three students, ~4 weeks, one laptop demo — a monolith is faster to build, test end-to-end, and debug live, while module boundaries (routes → services → models) keep the code organised and testable.

```mermaid
flowchart TD
    subgraph Presentation["Presentation tier — React + Vite + Tailwind (port 5173)"]
        UI["Pages: Dashboard · Fleet · Missions · Planner<br/>Scenario Lab · Simulator · Analytics · Quality Center"]
        MAP["Leaflet / OpenStreetMap map"]
        CHART["Recharts charts"]
        CLIENT["API client (services/api.js)<br/>attaches JWT Bearer token"]
        UI --> MAP
        UI --> CHART
        UI --> CLIENT
    end

    subgraph Application["Application tier — FastAPI (port 8000)"]
        ROUTES["api/routes/ — thin HTTP layer<br/>auth · fleet · missions · planner · recommendation<br/>scenarios · simulator · analytics · quality · health"]
        DEPS["api/deps.py — get_current_user / require_roles<br/>401 unauthenticated · 403 wrong role"]
        SCHEMAS["schemas/ — Pydantic validation<br/>bounds, enums, lengths"]
        SERVICES["services/ — business logic<br/>state machine · haversine/battery engine<br/>rule-based scoring · scenario analysis<br/>simulator guards · analytics/PDF · QA metrics"]
        SECURITY["core/security.py — PBKDF2 hashing<br/>HS256 JWT sign/verify"]
        ROUTES --> DEPS
        ROUTES --> SCHEMAS
        ROUTES --> SERVICES
        DEPS --> SECURITY
    end

    subgraph Data["Data tier — SQLAlchemy ORM"]
        MODELS["models/core.py — 17 tables<br/>check + unique constraints, indexes"]
        DB[("SQLite — verified locally<br/>PostgreSQL 16 Docker — configured,<br/>not verified on team laptop")]
        MODELS --> DB
    end

    CLIENT -->|"REST /api (JSON, JWT)"| ROUTES
    SERVICES --> MODELS
    ROUTES -.->|"Swagger UI /docs"| DOCS["Interactive API docs"]
```

### 1.2 Request flow (every feature follows it)

1. The React page calls the API client, which attaches `Authorization: Bearer <JWT>`.
2. A route function in `api/routes/` receives the request; FastAPI validates the body against a Pydantic schema (invalid → `422` before any logic runs).
3. Dependencies resolve the current user from the JWT (`401` if missing/invalid/expired/inactive) and check the role (`403` if insufficient).
4. The route delegates to a service function in `services/`. All business rules live there; routes stay thin.
5. The service reads/writes SQLAlchemy models, appends mission-event/audit records where relevant, and commits as one transaction. Business-rule failures raise a module error that the route converts to `400/404/409` with an explanatory message.
6. The response (Pydantic output model or plain dict for computed results) is rendered by the page, including loading/empty/error states.

### 1.3 Technology choices and rationale

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 18 + Vite + Tailwind CSS | Fast dev server, component reuse, utility styling for a small team. Port 5173 is set in `vite.config.js`; `/api` is proxied to `localhost:8000`. |
| Maps / charts | Leaflet + OpenStreetMap, Recharts | Free tiles, no API key; declarative charts from API data. Tiles need internet; manual coordinates work offline. |
| Backend | FastAPI + Pydantic | Typed schemas give validation + free OpenAPI/Swagger docs; async-capable but used synchronously for simplicity. |
| ORM / DB | SQLAlchemy 2.0; SQLite verified, PostgreSQL 16 (Docker) configured | Same models run on both via `DATABASE_URL`. SQLite needs zero setup on student laptops — the verified demo path. |
| Auth | PBKDF2-HMAC-SHA256 (stdlib) + hand-rolled HS256 JWT | Avoids native bcrypt build problems on Windows; small, auditable security code the team can explain in viva. |
| PDF | ReportLab | Pure-Python A4 report generation from records. |
| Tests | Pytest (+ coverage), Postman collection, Playwright E2E prepared (not executed), GitHub Actions workflow prepared (not run) | 77 tests, 91% coverage verified on the team laptop 2026-12-23. |

---

## 2. Module Design

| # | Module | Backend (routes → service) | Frontend page | Responsibility | SRS IDs |
|---|---|---|---|---|---|
| 1 | Auth & Users | `routes/auth.py` → `auth_service` | Login (in `App.jsx`) | Login/JWT, current user, admin user management, operator directory | REQ-AUTH-01…04 |
| 2 | Fleet | `routes/fleet.py` → `fleet_service` | `FleetPage` | Drone CRUD/search/filter, maintenance records, soft-deactivate | REQ-FLEET-01…04 |
| 3 | Missions | `routes/missions.py` → `mission_service` | `MissionsPage` | Mission CRUD/duplicate, lifecycle state machine, assignment + overlap prevention, events | REQ-MISS-01…06 |
| 4 | Mission Planner | `routes/planner.py` → `planner_service` | `PlannerPage` | Waypoints CRUD/reorder, haversine distance/duration, battery GO/NO-GO, what-if warning | REQ-PLAN-01…04 |
| 5 | Recommendation | `routes/recommendation.py` → `recommendation_service` | Recommendation panel in `PlannerPage` | Rule-based ranked scoring 55/20/25, hard-gate rejections with reasons | REQ-REC-01…02 |
| 6 | Scenario Lab | `routes/scenarios.py` → `scenario_service` | `ScenarioLabPage` | Dynamic scenarios/locations/parameters, priority analysis, no double assignment, rerun history | REQ-SCEN-01…03 |
| 7 | Simulator | `routes/simulator.py` → `simulator_service` | `SimulatorPage` | Start guards, progress/pause/resume, complete/abort state + battery sync | REQ-SIM-01…04 |
| 8 | Dashboard & Analytics | `routes/analytics.py` → `analytics_service` | `DashboardPage`, `AnalyticsPage` | Live KPIs/alerts, filtered breakdowns + charts, PDF report | REQ-ANLY-01…03 |
| 9 | Quality Center | `routes/quality.py` → `quality_service` | `QualityCenterPage` | Test cases/runs, defect lifecycle, metrics, requirement coverage, idempotent real-history seed | REQ-QA-01…05 |
| — | System | `routes/health.py`, `main.py`, `api/deps.py`, `core/` | All pages | Health endpoint, API docs, security baseline, DB-driven behaviour | REQ-SYS-01…05 |

Cross-module reuse is explicit: the Scenario Lab reuses the recommendation engine's weights and hard gates; the Simulator reuses the planner's feasibility engine as a start guard; Analytics reads the same mission/execution/assignment records the other modules write. There is one source of truth — the database.

---

## 3. Class Design

The domain model is 17 SQLAlchemy classes in `backend/app/models/core.py`, plus three enums (`Role`, `DroneStatus`, `MissionStatus`) and the `MISSION_TRANSITIONS` table. Key fields and relations:

```mermaid
classDiagram
    class User {
        +int id
        +str name
        +str email "unique"
        +str password_hash
        +Role role
        +bool is_active
        +datetime created_at
    }
    class Drone {
        +int id
        +str code "unique"
        +str name
        +str model
        +float battery_percent "0-100"
        +float battery_health "0-100"
        +float max_flight_minutes ">0"
        +float payload_capacity_kg ">=0"
        +DroneStatus status
        +datetime last_maintenance_date
        +bool is_active
    }
    class MaintenanceRecord {
        +int id
        +int drone_id FK
        +str description
        +datetime performed_at
        +datetime next_due_at
    }
    class Mission {
        +int id
        +str title
        +str category
        +str description
        +MissionStatus status
        +str priority
        +float altitude_m ">0"
        +float speed_kmh ">0"
        +float battery_reserve_percent "0-90"
        +datetime scheduled_start
        +datetime scheduled_end
        +int created_by_id FK
    }
    class Waypoint {
        +int id
        +int mission_id FK
        +int sequence
        +str name
        +float latitude "-90..90"
        +float longitude "-180..180"
    }
    class MissionAssignment {
        +int id
        +int mission_id FK
        +int drone_id FK
        +int operator_id FK
        +datetime assigned_at
    }
    class Execution {
        +int id
        +int mission_id FK
        +int drone_id FK
        +datetime started_at
        +datetime finished_at
        +str result "running/paused/completed/aborted"
        +float battery_used_percent
        +float distance_km
        +str notes "progress snapshot JSON"
    }
    class MissionEvent {
        +int id
        +int mission_id FK
        +str event_type
        +str message
        +datetime created_at
    }
    class Scenario {
        +int id
        +str title
        +str description
        +str category
        +int created_by_id FK
    }
    class ScenarioLocation {
        +int id
        +int scenario_id FK
        +str name
        +float latitude
        +float longitude
        +str priority
        +float estimated_duration_minutes
    }
    class ScenarioParameter {
        +int id
        +int scenario_id FK
        +float battery_reserve_percent
        +str constraints "JSON: payload/speed/altitude/base/notes"
    }
    class ScenarioResult {
        +int id
        +int scenario_id FK
        +str summary
        +int covered_locations
        +int uncovered_locations
        +datetime created_at
    }
    class ScenarioAssignment {
        +int id
        +int result_id FK
        +int location_id FK
        +int drone_id FK
        +bool feasible
        +str explanation
        +float estimated_battery_use_percent
    }
    class AuditLog {
        +int id
        +int user_id FK
        +str action
        +str entity
        +int entity_id
        +str details
        +datetime created_at
    }
    class TestCase {
        +int id
        +str code "unique"
        +str title
        +str requirement_ref
        +str module
        +str preconditions
        +str steps
        +str expected_result
        +str actual_result
        +str status
        +str source "manual/automated"
        +str priority
    }
    class TestRun {
        +int id
        +str name
        +str source
        +int total
        +int passed
        +int failed
        +int blocked
        +int test_case_id FK
        +str status
        +str actual_result
        +str executed_by
        +datetime executed_at
    }
    class Defect {
        +int id
        +str code "unique"
        +str title
        +str description
        +str severity
        +str status "open/fixed/closed/reopened"
        +int test_case_id FK
        +str found_in
        +str root_cause
        +str fix
        +datetime resolved_at
    }

    User "1" --> "0..*" Mission : creates
    User "1" --> "0..*" Scenario : creates
    User "1" --> "0..*" MissionAssignment : operates
    User "1" --> "0..*" AuditLog : acts
    Drone "1" --> "0..*" MaintenanceRecord : has
    Drone "1" --> "0..*" MissionAssignment : assigned to
    Drone "1" --> "0..*" Execution : flies (simulated)
    Drone "1" --> "0..*" ScenarioAssignment : proposed for
    Mission "1" *-- "0..*" Waypoint : contains (cascade)
    Mission "1" --> "0..*" MissionAssignment : has
    Mission "1" --> "0..*" Execution : runs
    Mission "1" --> "0..*" MissionEvent : logs
    Scenario "1" *-- "0..*" ScenarioLocation : contains (cascade)
    Scenario "1" --> "0..*" ScenarioParameter : configured by
    Scenario "1" *-- "0..*" ScenarioResult : analysed (cascade)
    ScenarioResult "1" *-- "0..*" ScenarioAssignment : decides (cascade)
    ScenarioLocation "1" --> "0..*" ScenarioAssignment : served by
    TestCase "1" --> "0..*" TestRun : executed as
    TestCase "1" --> "0..*" Defect : raises
```

Design notes:

- **Enums as strings** (`Role`, `DroneStatus`, `MissionStatus` are `str` enums) keep DB values and JSON identical and human-readable.
- **Cascade delete-orphan** only where the child has no meaning alone (waypoints of a mission, locations/results of a scenario, assignments of a result). Everything historical (executions, events, audit logs) is kept.
- **Two deliberate JSON-in-text fields**, documented in code: `Execution.notes` holds the simulator progress snapshot, and `ScenarioParameter.constraints` holds the extended parameter set. This avoided schema migrations on the team's existing database (Alembic not implemented) — a pragmatic trade-off, named honestly rather than hidden.
- `TestRun` supports both suite-level aggregate runs (`total/passed/failed/blocked`) and single-case executions (`test_case_id/status/actual_result/executed_by`), so seeded real suite history and human-recorded manual runs coexist without inventing per-test data.

---

## 4. Database Design (ERD)

All 17 tables with foreign-key relations. Primary keys are surrogate integer `id`s; natural uniqueness is enforced where it matters (`users.email`, `drones.code`, `test_cases.code`, `defects.code`).

```mermaid
erDiagram
    users ||--o{ missions : "created_by_id"
    users ||--o{ scenarios : "created_by_id"
    users ||--o{ mission_assignments : "operator_id"
    users ||--o{ audit_logs : "user_id"
    drones ||--o{ maintenance_records : "drone_id"
    drones ||--o{ mission_assignments : "drone_id"
    drones ||--o{ executions : "drone_id"
    drones ||--o{ scenario_assignments : "drone_id"
    missions ||--o{ waypoints : "mission_id"
    missions ||--o{ mission_assignments : "mission_id"
    missions ||--o{ executions : "mission_id"
    missions ||--o{ mission_events : "mission_id"
    scenarios ||--o{ scenario_locations : "scenario_id"
    scenarios ||--o{ scenario_parameters : "scenario_id"
    scenarios ||--o{ scenario_results : "scenario_id"
    scenario_results ||--o{ scenario_assignments : "result_id"
    scenario_locations ||--o{ scenario_assignments : "location_id"
    test_cases ||--o{ test_runs : "test_case_id"
    test_cases ||--o{ defects : "test_case_id"

    users {
        int id PK
        string name
        string email UK
        string password_hash
        enum role
        boolean is_active
        datetime created_at
    }
    drones {
        int id PK
        string code UK
        string name
        string model
        float battery_percent
        float battery_health
        float max_flight_minutes
        float payload_capacity_kg
        enum status
        datetime last_maintenance_date
        boolean is_active
        datetime created_at
    }
    maintenance_records {
        int id PK
        int drone_id FK
        text description
        datetime performed_at
        datetime next_due_at
    }
    missions {
        int id PK
        string title
        string category
        text description
        enum status
        string priority
        float altitude_m
        float speed_kmh
        float battery_reserve_percent
        datetime scheduled_start
        datetime scheduled_end
        int created_by_id FK
        datetime created_at
    }
    waypoints {
        int id PK
        int mission_id FK
        int sequence
        string name
        float latitude
        float longitude
    }
    mission_assignments {
        int id PK
        int mission_id FK
        int drone_id FK
        int operator_id FK
        datetime assigned_at
    }
    executions {
        int id PK
        int mission_id FK
        int drone_id FK
        datetime started_at
        datetime finished_at
        string result
        float battery_used_percent
        float distance_km
        text notes
    }
    mission_events {
        int id PK
        int mission_id FK
        string event_type
        text message
        datetime created_at
    }
    scenarios {
        int id PK
        string title
        text description
        string category
        int created_by_id FK
        datetime created_at
    }
    scenario_locations {
        int id PK
        int scenario_id FK
        string name
        float latitude
        float longitude
        string priority
        float estimated_duration_minutes
    }
    scenario_parameters {
        int id PK
        int scenario_id FK
        float battery_reserve_percent
        text constraints
    }
    scenario_results {
        int id PK
        int scenario_id FK
        text summary
        int covered_locations
        int uncovered_locations
        datetime created_at
    }
    scenario_assignments {
        int id PK
        int result_id FK
        int location_id FK
        int drone_id FK
        boolean feasible
        text explanation
        float estimated_battery_use_percent
    }
    audit_logs {
        int id PK
        int user_id FK
        string action
        string entity
        int entity_id
        text details
        datetime created_at
    }
    test_cases {
        int id PK
        string code UK
        string title
        string requirement_ref
        string module
        text preconditions
        text steps
        text expected_result
        text actual_result
        string status
        string source
        string priority
        datetime created_at
    }
    test_runs {
        int id PK
        string name
        string source
        int total
        int passed
        int failed
        int blocked
        datetime executed_at
        int test_case_id FK
        string status
        text actual_result
        string executed_by
    }
    defects {
        int id PK
        string code UK
        string title
        text description
        string severity
        string status
        int test_case_id FK
        datetime created_at
        datetime resolved_at
        string found_in
        text root_cause
        text fix
    }
```

**Integrity rules in the schema itself** (so no client can persist invalid data):

- Check constraints: drone battery/health 0–100, `max_flight_minutes > 0`, payload ≥ 0; mission reserve 0–90, altitude > 0, speed > 0; waypoint/scenario-location latitude −90…90, longitude −180…180.
- Unique constraints: `users.email`, `drones.code`, `test_cases.code`, `defects.code`.
- Indexes on foreign keys and common filters (`missions.status/category`, `drones.code`, `users.email`, …).
- Nullable FKs where history must survive (`executions.drone_id`, `scenario_assignments.drone_id/location_id`, `audit_logs.user_id`, `defects.test_case_id`).
- Schema creation: `Base.metadata.create_all` at startup plus `ensure_added_columns()` adding Step 9 QA columns to pre-existing databases. **Alembic is not implemented** — a known limitation (SRS §5).

---

## 5. Behavioural Design

### 5.1 Sequence: login and authenticated request

```mermaid
sequenceDiagram
    actor U as User (browser)
    participant FE as React app
    participant R as routes/auth.py
    participant S as auth_service
    participant DB as Database

    U->>FE: enter email + password
    FE->>R: POST /api/auth/login
    R->>S: authenticate(email, password)
    S->>DB: find user by lower-cased email
    alt user missing, inactive, or PBKDF2 verify fails
        S-->>R: AuthError
        R-->>FE: 401 Invalid email or password
    else credentials valid
        S->>S: create HS256 JWT (sub, role, exp)
        S->>DB: audit log "auth.login" + commit
        S-->>R: user + token
        R-->>FE: 200 {access_token, token_type, user}
        FE->>FE: store token, show app shell
    end
    U->>FE: open a protected page
    FE->>R: GET /api/... with Bearer token
    R->>R: get_current_user: verify signature + expiry, load active user
    alt no/invalid token
        R-->>FE: 401
    else role not allowed for this route
        R-->>FE: 403
    else allowed
        R-->>FE: 200 data
    end
```

### 5.2 Sequence: recommendation then assignment

```mermaid
sequenceDiagram
    actor P as Planner
    participant FE as Planner page
    participant REC as recommendation_service
    participant PLAN as planner_service
    participant MIS as mission_service
    participant DB as Database

    P->>FE: open mission, request recommendations (payload, return-to-start)
    FE->>REC: POST /api/missions/{id}/recommendations
    REC->>DB: load mission, waypoints, all drones, bookings, maintenance
    REC->>PLAN: haversine route distance + duration
    loop every drone in fleet
        REC->>REC: hard gates (available? battery vs reserve?<br/>endurance? payload? overlap? maintenance overdue?)
        alt any gate fails
            REC->>REC: rejected + explicit reasons
        else eligible
            REC->>REC: score = 55% margin + 20% health + 25% headroom
        end
    end
    REC-->>FE: ranked candidates, components, strengths,<br/>rejections with reasons, best drone summary
    P->>FE: choose best drone, assign (+ operator)
    FE->>MIS: POST /api/missions/{id}/assign
    MIS->>DB: mission validated? drone active + available?<br/>operator active? window overlap?
    alt any check fails
        MIS-->>FE: 400/409 with reason (nothing written)
    else all pass
        MIS->>DB: insert assignment, status=assigned,<br/>mission event + audit log, commit
        MIS-->>FE: updated mission
    end
```

Note the defence in depth: recommendation *advises*, but assignment *re-checks* availability and overlap at write time — a drone that became busy between the two calls is still refused.

### 5.3 Sequence: simulation completion

```mermaid
sequenceDiagram
    actor O as Operator
    participant FE as Simulator page
    participant SIM as simulator_service
    participant PLAN as planner_service
    participant DB as Database

    O->>FE: press Start on a scheduled mission
    FE->>SIM: POST /api/missions/{id}/simulation/start
    SIM->>DB: load mission, latest assignment, drone
    SIM->>PLAN: calculate_plan (GO / NO-GO)
    alt not scheduled, no/unavailable drone, <2 waypoints, or NO-GO
        SIM-->>FE: 409 with the specific reason(s)
    else guards pass
        SIM->>DB: create execution (running), mission=running,<br/>drone=in_mission, event + audit, commit
        SIM-->>FE: simulation state + plan figures
    end
    loop animated flight (frontend timer)
        FE->>FE: move drone along route, drain battery
        FE->>SIM: POST .../simulation/progress
        SIM->>SIM: validate (not backwards, index in route, not paused)
        SIM->>DB: save progress snapshot
    end
    opt pause / resume
        O->>FE: Pause, then Resume
        FE->>SIM: POST .../pause, POST .../resume
        SIM->>DB: execution result paused / running
    end
    FE->>SIM: route finished -> POST .../simulation/complete
    SIM->>DB: execution=completed, mission=completed,<br/>drone=available, drone battery = remaining,<br/>event + audit, commit
    SIM-->>FE: final state
    Note over FE,DB: Abort instead: execution=aborted,<br/>mission=failed, drone=available<br/>with battery at abort point
```

### 5.4 Mission lifecycle (state diagram)

```mermaid
stateDiagram-v2
    [*] --> created : create / duplicate
    created --> validated : validate
    created --> cancelled : cancel
    validated --> assigned : assign available drone
    validated --> cancelled : cancel
    assigned --> scheduled : schedule (needs start time)
    assigned --> cancelled : cancel
    scheduled --> running : start (transition or simulator guards)
    scheduled --> cancelled : cancel
    running --> completed : operator confirms / simulator route finishes
    running --> failed : fail / simulator abort
    completed --> [*]
    failed --> [*]
    cancelled --> [*]
```

Rules encoded in `MISSION_TRANSITIONS` (`models/core.py`) and enforced in `mission_service.transition`:

- Only the arrows above are legal; anything else is rejected with the allowed set named. `completed` / `failed` / `cancelled` are final — no outgoing transitions, and such missions cannot be edited.
- Reassignment is allowed while `assigned` (assign again replaces the effective assignment; history rows are kept, latest wins).
- The scheduled window is a booking window only: time passing never moves a mission. `running → completed` happens by operator confirmation or simulator route completion (design decision, 2026-12-19).
- Drone status mirrors execution: `running` ⇒ drone `in_mission`; `completed`/`failed` ⇒ drone back to `available` (unless manually put in maintenance/inactive, which is not overridden).

---

## 6. Key Algorithms and Formulas

All formulas are stated to the user in API responses — no hidden magic.

**Route distance (haversine).** For consecutive waypoints, great-circle distance with Earth radius 6371 km; total = sum of legs, plus the return leg to waypoint 1 when `return_to_start` is on.
**Duration.** `duration_min = distance_km / speed_kmh × 60`.
**Effective endurance.** `max_flight_minutes × battery_health / 100`.
**Battery required.** `duration_min / effective_endurance × 100` (percent).
**Feasibility (GO)** iff waypoints ≥ 2, drone known, `battery_required ≤ battery_percent − reserve`, and `duration ≤ effective_endurance`. Otherwise NO-GO with each failing reason and its numbers.
**Recommendation score** (eligible drones only):
`score = 0.55 × margin_score + 0.20 × battery_health + 0.25 × headroom_score`, where
`margin_score = clamp((battery − required − reserve) / max(100 − reserve, 1) × 100)` and
`headroom_score = clamp((effective_endurance − duration) / effective_endurance × 100)`.
**Scenario analysis.** Locations in priority order (critical, high, normal, low); per location, round trip base → location → base + on-site minutes is converted to duration/battery with the scenario parameters, drones are gated and scored exactly as in recommendation, the best remaining drone is chosen, and a used drone is removed from the pool for the rest of the run.
**Analytics.** Completion % = `completed / (completed + failed) × 100` (finished only); utilisation % = `in_mission / active × 100`; low-battery alert < 25%; maintenance alert = maintenance status or past next-due date; average duration from finished executions, falling back to scheduled windows with the source and sample count named.
**Quality metrics.** Pass rate = `passed / (passed + failed)` (blocked reported separately); closure rate = `closed / total defects`; requirement coverage = share of test cases with a `requirement_ref` + distinct refs (no invented denominator).

---

## 7. Design Decisions and Patterns

| Decision / pattern | Rationale |
|---|---|
| **Service layer, thin routes** | Business rules are unit-testable without HTTP; routes only translate HTTP ↔ service calls and errors ↔ status codes. This is how 77 tests reach 91% coverage. |
| **State machine as a data table** (`MISSION_TRANSITIONS`) | The lifecycle is one readable dict, enforced in one place, and directly unit-tested; illegal transitions fail with the allowed set in the message. |
| **Allowlist assignment** (only `status == available` may be assigned/recommended/simulated) | Born from a real defect found in Step 3 (an in-mission drone was assignable). Checking "is available" instead of blacklisting bad states means any future status is safe by default. Regression-tested. |
| **Soft delete for drones/users** (`is_active`) | History (assignments, executions, audit) must survive; a deactivated drone disappears from operations but not from the record. |
| **DB constraints + schema validation + service rules** (three layers) | Pydantic rejects malformed input (`422`), services reject rule violations (overlap, lifecycle), and check/unique constraints make invalid data unpersistable even by a rogue client. |
| **Rule-based scoring with published weights** | Explainable in viva and to operators; honestly labelled, never marketed as AI. Components and rejection reasons are returned, not just a number. |
| **Audit log + mission events in the same transaction** | Every significant action records who did what; history can never claim an action that rolled back. |
| **Idempotent seeding** | Demo users/drones and real QA history are inserted only if absent (checked by email/code), so reseeding and app restarts never duplicate or overwrite user edits. Seed records are ordinary editable rows. |
| **SQLite fallback, PostgreSQL-ready** | Zero-setup verified path for student laptops; `DATABASE_URL` switches to PostgreSQL 16 (Docker config provided, not verified on the team laptop) with no code change. |
| **Frontend animates, backend decides** (simulator) | The browser owns smooth animation; the backend owns truth (guards, state, battery write-back) and validates reported progress. |
| **JSON snapshot fields** (`executions.notes`, `scenario_parameters.constraints`) | Avoided migrations on a live student database without Alembic; documented in code. Trade-off accepted knowingly. |
| **Deterministic ordering** | Recommendation ties break by drone code; lists order by code/id — same data, same answer, every run (important for tests and demos). |

---

## 8. API Design Summary

Base path `/api`. All routes except `POST /auth/login` and `GET /health` require a Bearer JWT. Interactive documentation: `http://localhost:8000/docs`.

| Module | Endpoints | Write roles |
|---|---|---|
| Health | `GET /health` | public |
| Auth & users | `POST /auth/login` · `GET /auth/me` · `GET /users/directory` (Admin/Planner) · `GET/POST /users`, `PATCH /users/{id}` | Admin (users) |
| Fleet | `GET/POST /drones` · `GET/PATCH/DELETE /drones/{id}` (DELETE = soft-deactivate) · `GET/POST /drones/{id}/maintenance` | Admin |
| Missions | `GET/POST /missions` · `GET/PATCH /missions/{id}` · `POST /missions/{id}/duplicate` · `POST /missions/{id}/assign` · `POST /missions/{id}/transition` · `GET /missions/{id}/events` | Admin, Planner |
| Planner | `GET/POST /missions/{id}/waypoints` · `PATCH/DELETE /missions/{id}/waypoints/{wp_id}` · `PUT /missions/{id}/waypoints/order` · `POST /missions/{id}/plan` | Admin, Planner (plan = any authenticated) |
| Recommendation | `POST /missions/{id}/recommendations` | any authenticated |
| Scenario Lab | `GET/POST /scenarios` · `GET/PATCH/DELETE /scenarios/{id}` · `GET/POST /scenarios/{id}/locations` · `PATCH/DELETE .../locations/{loc_id}` · `GET/PUT /scenarios/{id}/parameters` · `POST /scenarios/{id}/analyze` · `GET /scenarios/{id}/results` | Admin, Planner |
| Simulator | `GET /missions/{id}/simulation` · `POST .../simulation/start|progress|pause|resume|complete|abort` | Admin, Planner, Operator (control) |
| Analytics | `GET /analytics/dashboard` · `GET /analytics` (filters) · `GET /analytics/report.pdf` | any authenticated |
| Quality | `GET /quality/metrics` · `GET/POST /quality/test-cases` · `PATCH/DELETE /quality/test-cases/{id}` · `POST /quality/test-cases/{id}/runs` · `GET /quality/test-runs` · `GET/POST /quality/defects` · `PATCH/DELETE /quality/defects/{id}` | Admin, Planner (record run: any authenticated) |

Conventions: JSON in/out; `201` on create; `204` on waypoint delete; errors as `{detail: "human-readable reason"}` with `401/403/404/409/422` used precisely; list endpoints accept `search`/filter query parameters; computed endpoints (plan, recommendations, analyze, metrics) return explanations alongside numbers.

---

## 9. Security Design

- **Password storage:** PBKDF2-HMAC-SHA256, 260,000 iterations, 16-byte random salt per password, stored as `pbkdf2_sha256$iterations$salt$digest`; verification uses `hmac.compare_digest` (constant-time). Plain-text passwords never touch the database or logs.
- **Tokens:** HS256 JWT (`sub` = user id, `role`, `exp`; default lifetime 480 minutes from settings). Signature verified with constant-time comparison; expired/tampered tokens are rejected. The secret comes from settings/environment (`dev-only-change-me` default must be changed outside the classroom demo).
- **Authorisation:** `get_current_user` dependency (401 for missing/invalid/expired token or inactive user) and `require_roles(...)` dependency (403 for wrong role) attached per route in the backend — the frontend hiding controls is cosmetic only. Role matrix: SRS §2.2.
- **Injection safety:** all data access through SQLAlchemy ORM with bound parameters; search text is data, never SQL. Covered by security tests.
- **Input validation:** Pydantic bounds on every field (lengths, numeric ranges, enums) plus DB check/unique constraints as the last line.
- **CORS:** restricted to configured frontend origins (`localhost:5173` / `127.0.0.1:5173` by default).
- **Auditability:** logins and all significant writes append audit-log rows with actor, action, entity, and details.
- **Known limits (honest):** no refresh tokens, no password-reset flow, no rate limiting/lockout, demo credentials are seeded and public within the class — acceptable for a local lab demo, not for production.

---

## 10. Frontend Design

- **Structure:** `frontend/src/` — `App.jsx` (shell, login, routing, sidebar), `pages/` (Dashboard, Fleet, Missions, Planner, ScenarioLab, Simulator, Analytics, QualityCenter), `services/api.js` (single API client attaching the JWT and normalising errors), `components/`, `hooks/`. React Router for navigation; protected app requires a token.
- **Maps:** Leaflet/OpenStreetMap in Planner, Scenario Lab, and Simulator; click-to-add waypoints with manual coordinate entry as the offline fallback (tiles need internet, logic does not).
- **Charts:** Recharts on Dashboard/Analytics, fed only by API aggregates.
- **Simulator animation:** the page animates the drone marker along the waypoint polyline on a timer (speed multiplier available), drains battery per the planner model, and reports progress to the backend, which validates and stores it; completion is only final when the backend confirms.
- **States:** pages implement loading, empty, and error states; verdict panels show GO/NO-GO, scores, reasons, and warnings exactly as the API explains them — the UI does not recompute business rules.
- **Role-aware UI:** controls a role cannot use are hidden/disabled for clarity, but the backend remains the enforcement point (a crafted request still gets `403`).
- **Dev configuration:** Vite on port 5173 (set in `vite.config.js`) proxying `/api` to `localhost:8000`; plain `npm run dev` is the only supported start command (see `USER-MANUAL.md` troubleshooting).

---

## 11. Deployment / Runtime View (verified local setup)

```
Windows laptop (verified)
├── Terminal 1: backend/  python -m uvicorn app.main:app --reload --port 8000
│     └── SQLite database file (auto-created; seed via python -m app.seed)
├── Terminal 2: frontend/ npm run dev        → http://localhost:5173
└── Browser: app on 5173 · API docs http://localhost:8000/docs
Optional (configured, NOT verified on team laptop):
└── docker-compose.yml → PostgreSQL 16, selected via DATABASE_URL
```

Startup sequence in `main.py`: create tables (`create_all`), add any missing QA columns to a pre-existing DB, idempotently seed real QA history (failure to seed never blocks startup), mount CORS and the nine routers under `/api`.

---

## 12. Traceability

Requirements → design: SRS §3 IDs map to modules in §2 above; the state diagram (§5.4) implements REQ-MISS-02/04/06; sequences (§5.1–5.3) implement REQ-AUTH-01/02, REQ-REC-01/02 + REQ-MISS-03, and REQ-SIM-01…04; formulas (§6) implement REQ-PLAN-02/03, REQ-REC-01, REQ-ANLY-01, REQ-QA-02/04. Verification evidence: `docs/sqe/TEST-REPORT.md` and the testing log in `docs/DEVELOPMENT_CHECKLIST.md` (77 passed, 91% coverage, 2026-12-23).
