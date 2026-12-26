# DroneOps Pakistan — Phase 0: Analysis & Architecture
Team: Abdul Hadi (Frontend/UI-UX) · Nouman Arshad (Backend/DB/Architecture) · Hassan Irfan (Simulation/Testing/SQE)
Courses: SCD + SQE · Civilian, simulation-only · ~4 weeks

## 1. Final architecture (modular three-tier, no microservices)
```
React + Vite + Tailwind (5173)
  pages/ components/ services(api client)/ hooks/
        │  REST /api (JSON, JWT)
FastAPI (8000) — Swagger at /docs
  api/routes/  →  services/ (business logic)  →  models/ (SQLAlchemy)
  auth · fleet · missions · planner · battery · recommendation
  simulation · scenarios · analytics · quality
        │
PostgreSQL 16 (Docker) — SQLite fallback for local dev without Docker
Leaflet/OpenStreetMap (2D) · Three.js (3D enhancement, existing game3d asset)
```
Key decisions & reasoning:
- **Monolith with clean modules**, not microservices: 3 students, 4 weeks,
  one deployable backend is faster to build, test and demo.
- **Business logic in services/**, routes stay thin → unit-testable without HTTP.
- **DB-level constraints** (battery 0–100, unique drone code/email, coordinate
  ranges) so invalid data cannot persist even if a client bypasses the UI.
- **Rule-based recommendation**, honestly labelled — no fake "AI".
- **Existing assets reused:** 2D dashboard logic (validation formulas),
  3D game (Three.js), Step 1–5 docs become SCD/SQE documentation base.

## 2. Requirements summary
Functional (traceable IDs in docs/scd + docs/sqe, FR-01…):
auth/RBAC (Admin/Planner/Operator), fleet CRUD + maintenance, mission CRUD +
lifecycle state machine, map planner with unlimited waypoints, distance/
duration/battery estimation, feasibility with explanations, recommendation
engine with accept/reject reasons, 2D simulator (start/pause/resume/stop),
dynamic Scenario Lab (instructor-entered, rerunnable, history preserved),
analytics + PDF from real records, QA Center (test cases/defects/metrics,
manual vs automated clearly separated), audit logs, search/filter everywhere.
Non-functional: validation everywhere, loading/empty/error states, responsive,
password hashing + backend authorization, API docs, ≥80% backend coverage
target, accessibility checks (Lighthouse/WAVE), no hardcoded operational data.

## 3. Database schema / ERD
Tables: users, drones, maintenance_records, missions, waypoints,
mission_assignments, executions, mission_events, scenarios,
scenario_locations, scenario_parameters, scenario_results,
scenario_assignments, audit_logs, test_cases, test_runs, defects.
```mermaid
erDiagram
  USERS ||--o{ MISSIONS : creates
  USERS ||--o{ AUDIT_LOGS : acts
  DRONES ||--o{ MAINTENANCE_RECORDS : has
  DRONES ||--o{ MISSION_ASSIGNMENTS : assigned
  MISSIONS ||--|{ WAYPOINTS : contains
  MISSIONS ||--o{ MISSION_ASSIGNMENTS : has
  MISSIONS ||--o{ EXECUTIONS : runs
  MISSIONS ||--o{ MISSION_EVENTS : logs
  SCENARIOS ||--|{ SCENARIO_LOCATIONS : needs
  SCENARIOS ||--o{ SCENARIO_RESULTS : analysed
  SCENARIO_RESULTS ||--|{ SCENARIO_ASSIGNMENTS : decides
  TEST_CASES ||--o{ DEFECTS : raises
```
Implemented in `backend/app/models/core.py` with constraints + indexes.
Migrations: Alembic to be added in Week 1 (create_all used only for foundation).

## 4. Folder structure
```
droneops-pakistan/
  frontend/  src/{pages,components,services,hooks}  (React+Vite+Tailwind)
  backend/   app/{api/routes,services,schemas,models,core,db}  tests/
  docs/      scd/  sqe/  PHASE-0-ARCHITECTURE.md  DEVELOPMENT_CHECKLIST.md
  tests/e2e/ (Playwright)
  docker-compose.yml  .env.example  README.md
```

## 5. MVP vs optional
**MVP (must work in demo):** auth+roles, fleet CRUD, mission CRUD+lifecycle,
map planner+waypoints, battery/feasibility, recommendation with reasons,
Scenario Lab (dynamic, rerunnable), 2D simulator, analytics+PDF, QA Center
with real test records, audit log, seed data (editable).
**Optional (only if MVP stable):** 3D integration polish, notifications,
advanced charts, cloud deployment, Urdu UI.

## 6. Four-week plan (realistic, test-as-you-go)
- **Week 1:** SRS final, DB + Alembic, auth/RBAC, dashboard shell, CI.
- **Week 2:** Fleet, users, missions, dynamic forms, validation, seed data.
- **Week 3:** Map planner, battery engine, recommendation, Scenario Lab, 2D sim.
- **Week 4:** Analytics/PDF, QA Center, Pytest+Playwright, bug-fix freeze,
  docs (SCD+SQE separate), demo rehearsal, 3D only if time.

## 7. Risks & mitigations
| Risk | Mitigation |
|---|---|
| Scope too big for 4 weeks | MVP list above; 3D optional; weekly freeze points |
| PostgreSQL setup friction | Docker compose + SQLite dev fallback |
| Map tiles offline in lab | Backup demo video; core logic works without tiles |
| Fake-looking data suspicion | Everything DB-backed; instructor can add live data |
| Auth security mistakes | Hashing, backend RBAC checks, security tests |
| Team integration conflicts | Feature branches, small PRs, code review, checklist |

## 8. Phase 0 status
Project scaffold created (frontend shell, FastAPI health endpoint, full DB
models, Docker/Postgres config, env template). Next: Module 8 auth + Module 2
fleet, each with API + UI + tests before moving on.
