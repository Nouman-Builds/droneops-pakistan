# DroneOps Pakistan
Intelligent Drone Mission Planning and Execution Management System for the Pakistani Context.

Civilian, simulation-only drone fleet & mission management platform for SCD + SQE.
Team: Abdul Hadi (Frontend/UI-UX) · Nouman Arshad (Backend/DB/Architecture) · Hassan Irfan (Simulation/Testing/SQE)

## Run locally

Windows easy way: double-click `START-BACKEND.bat`, then `START-FRONTEND.bat`,
then open http://localhost:5173 (admin@droneops.pk / Admin@123).
Full guide (Roman Urdu): `RUN-COMMANDS.md`.

Backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |  macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

Frontend:
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:5173

Database (PostgreSQL via Docker):
```bash
docker compose up -d
```
Without Docker, backend falls back to SQLite for local development (DATABASE_URL).

## Status — Final (Steps 0–11)
All modules live: Auth/RBAC, Fleet, Missions, Map Planner + Battery
Engine, Recommendation Engine (rule-based, not AI), Scenario Lab,
Flight Simulator, Live Dashboard/Analytics/PDF, Quality Center.
Steps 0–10 verified on Nouman's laptop; Step 10 Full Testing
2026-12-23: **77 tests passed, 91% coverage** (boundary, security,
integration, performance-smoke suites included). 6 real defects found,
fixed, regression-tested and closed (3 found by Nouman's manual
testing). Step 11 (2026-12-23) completes the documentation pack below;
its final badge/package awaits Nouman's laptop confirmation.
Playwright E2E and GitHub Actions are prepared, not yet executed.
SQLite is the verified local database; PostgreSQL via Docker Compose
is configured but not yet verified on the team's laptops. The system
is civilian and simulation-only — no real drone is controlled.
See docs/DEVELOPMENT_CHECKLIST.md — nothing is marked complete or
tested unless it has actually been run.

## Documentation index
SCD:
- `docs/scd/SRS.md` — requirements (REQ-* IDs traced in the RTM)
- `docs/scd/DESIGN.md` — architecture, class/ERD/sequence/state diagrams
- `docs/scd/USER-MANUAL.md` — install, run, module usage, troubleshooting

SQE:
- `docs/sqe/TEST-PLAN.md` — objectives, levels, entry/exit criteria
- `docs/sqe/RTM.md` — requirement → module → test traceability
- `docs/sqe/TEST-REPORT.md` — executed results and limitations
- `docs/sqe/SQE-REPORT.md` — lifecycle, metrics, defect analysis
- `docs/sqe/DEFECT-REGISTER.md` — 6 real defects, root cause and fix
- `docs/sqe/evidence/README.md` — before/after screenshots and quality
  command outputs, Steps 5–11, plus code-refactoring pairs

Demo & deployment:
- `docs/DEMO-SCRIPT.md` — 10-minute instructor demo with backup plan
- `docs/VIVA-QA.md` — 25 likely viva questions with answers
- `docs/DEPLOYMENT.md` — verified local path; Docker/PostgreSQL path
  marked unverified; not deployed to cloud
- `docs/PHASE-0-ARCHITECTURE.md`, `docs/DEVELOPMENT_CHECKLIST.md`
