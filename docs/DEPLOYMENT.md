# Deployment Guide — DroneOps Pakistan

**Official title:** Intelligent Drone Mission Planning and Execution Management
System for the Pakistani Context
**Group 9:** Abdul Hadi (frontend / UI-UX) · Nouman Arshad (backend / database /
architecture) · Hassan Irfan (simulation / testing / SQE)

> **Status, stated honestly:** DroneOps Pakistan is **not deployed to any cloud
> or public server**. The **verified** path is local development on Nouman's
> Windows laptop with **SQLite** (Steps 0–10, 77 tests / 91% coverage verified
> 2026-12-23). The **Docker + PostgreSQL** path is configured in the repo but
> **UNVERIFIED on the team laptop**. This document keeps those two paths
> clearly separated — do not present the second as done.

---

## 1. Verified local path (VS Code commands, Windows)

Project location on Nouman's laptop — note the **nested** folder from zip
extraction; always use the inner one:

```
C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan
```

### 1.1 Backend (Terminal 1)

```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
python -m pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload
```

- Always `python -m uvicorn` — bare `uvicorn` is **not on PATH** on this laptop
  and fails with "not recognized".
- Success line: `Uvicorn running on http://127.0.0.1:8000`.
  API docs: `http://localhost:8000/docs`.
- `python -m app.seed` creates tables and seeds demo users/drones; seeded
  drones D-001…D-004 appearing alongside manual drones D-01…D-03 is expected,
  not data loss.
- Leave this terminal running. A terminal running a server **cannot** take new
  commands — open a new one with the `+` button.

### 1.2 Frontend (Terminal 2, new terminal via `+`)

```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
npm install
npm run dev
```

- Plain `npm run dev` only — port 5173 is already set in `vite.config.js`
  (which also proxies `/api` to `http://localhost:8000`). Appending
  `--port 5173` previously made Vite treat `5173` as a root folder and serve 404.
- **Read the `Local:` line Vite prints** and open exactly that URL
  (normally `http://localhost:5173`); if the port was busy, Vite chooses
  another and the printed line is authoritative.
- Stale page after an update → `Ctrl+F5` hard refresh.

### 1.3 Demo logins (seeded, local only)

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@droneops.pk` | `Admin@123` |
| Mission Planner | `planner@droneops.pk` | `Planner@123` |
| Drone Operator | `operator@droneops.pk` | `Operator@123` |

### 1.4 Tests (verified command)

```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
python -m pytest --cov=app
```

Verified result 2026-12-23: **77 passed, 91% coverage**. See
`docs/sqe/TEST-REPORT.md`.

### 1.5 Common local errors

| Symptom | Cause / fix |
|---|---|
| `uvicorn is not recognized` | Use `python -m uvicorn ...` (PATH issue). |
| `Cannot find path ...\backend` | Wrong folder — run `dir`; `cd` into the inner `droneops-pakistan` folder. |
| Login fails / API not connected | Backend terminal not running; check `http://localhost:8000/docs`. |
| Old page after update | `Ctrl+F5`; also confirm the `Local:` port you opened. |
| Typing into a running server does nothing | Open a new terminal with `+`. |

---

## 2. Docker + PostgreSQL path — ⚠️ UNVERIFIED on the team laptop

The repo ships `docker-compose.yml` (PostgreSQL 16 service `db`, database/user
`droneops`, port `5432`, named volume `droneops_data`) and `.env.example`.
This path is **configured, not verified**: it has not been run end-to-end on
Nouman's laptop, so treat the commands below as the intended procedure to
verify, not as a proven recipe.

```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan

# 1. Start PostgreSQL
docker compose up -d

# 2. Point the backend at PostgreSQL (copy .env.example to backend/.env
#    or set the variable in the terminal; use the credentials defined
#    in docker-compose.yml / .env.example — change them outside local dev)
$env:DATABASE_URL = "postgresql+psycopg2://<user>:<password>@localhost:5432/droneops"

# 3. Seed and run the backend against PostgreSQL
cd backend
python -m app.seed
python -m uvicorn app.main:app --reload

# 4. Frontend as usual (new terminal)
cd ..\frontend
npm run dev
```

Verification still owed before claiming this path works: fresh
`docker compose up -d`, seed against PostgreSQL, login, full demo flow, and
`python -m pytest` with `DATABASE_URL` set — then record the result in
`docs/sqe/TEST-REPORT.md`. Until then, SQLite remains the only verified
database.

---

## 3. Environment variables

Defined in `backend/app/core/config.py` (pydantic-settings, reads
`backend/.env`); template in `.env.example`.

| Variable | Default (code) | Purpose / notes |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./droneops_dev.db` | SQLAlchemy connection string. Local verified path uses the SQLite default; set to the PostgreSQL URL for the Docker path (§2, unverified). |
| `SECRET_KEY` | `dev-only-change-me` | Signs JWTs (HS256). **Must be changed to a long random secret in any production deployment** — anyone with this key can forge tokens, including admin tokens. Never commit a real value. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` (8 hours) | JWT lifetime. Shorten for production; there is no refresh-token flow yet, so expiry means re-login. |
| CORS origins (`cors_origins` in `config.py`) | `http://localhost:5173`, `http://127.0.0.1:5173` | Browser origins allowed to call the API. In production this must list the real frontend origin only — not `*`. Currently set in code, not via env var. |

Example `.env` shape (values are placeholders — see `.env.example`):

```env
DATABASE_URL=sqlite:///./droneops_dev.db
SECRET_KEY=change-me-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=480
```

---

## 4. Frontend production build

```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
npm install
npm run build
```

- Output: static files in `frontend/dist/` (verified build 2026-12-23:
  succeeded, ~823 kB JS with a chunk-size warning only).
- `npm run preview` serves the build locally for a smoke check.
- In production, `dist/` is served by a static host or reverse proxy, and
  `/api` requests must reach the backend (the Vite dev proxy does this only in
  development — production needs equivalent proxy/rewrite configuration).

---

## 5. Production notes (what a real deployment would still need)

None of the following is in place today; this is the honest gap list, not a
claim of deployment.

- **Reverse proxy + HTTPS:** put Nginx/Caddy (or a platform equivalent) in
  front of Uvicorn and the static `dist/` build; terminate TLS there, redirect
  HTTP → HTTPS, and serve frontend and `/api` from one origin to simplify CORS.
- **Secrets:** set a strong random `SECRET_KEY`, real database credentials,
  and remove/rotate the seeded demo accounts (`Admin@123` etc. must never
  exist in production). Keep secrets in environment/secret manager, not git.
- **Database:** PostgreSQL (Docker path §2) with scheduled **backups** of the
  data volume/database and a tested restore; SQLite is for local development
  and the verified demo only.
- **Migrations:** **Alembic is not implemented.** Schema creation is
  `Base.metadata.create_all` plus a small additive-columns shim
  (`backend/app/db/session.py`) that adds missing columns to existing tables.
  That is adequate for a semester project but cannot handle renames, type
  changes, or rollbacks — Alembic is required before real production use.
- **Process management:** run Uvicorn under a supervisor (systemd, Docker, or
  platform service) with restart-on-failure; `--reload` is development-only.
- **CI:** `.github/workflows/tests.yml` (pytest + coverage, frontend build) is
  **prepared but has not run** — the project has not been pushed to GitHub.
  Playwright E2E (`tests/e2e/`) is likewise prepared, not executed. Do not
  claim CI/E2E results until both have actually run and been recorded.
- **Hardening still owed:** rate limiting on login, security headers,
  structured logging/monitoring, and a formal usability/accessibility pass.

---

## 6. What we claim, precisely

- ✅ Runs locally on the team laptop (SQLite), verified step by step with
  screenshots in `docs/sqe/evidence/`; 77 tests, 91% coverage (2026-12-23).
- ✅ Frontend production build succeeds (`npm run build` → `dist/`).
- ⚠️ Docker/PostgreSQL configured, **unverified** on the team laptop.
- ❌ Not deployed to cloud or any public server; no public URL exists.
- ❌ E2E and CI prepared, **not run**; no results claimed for either.
