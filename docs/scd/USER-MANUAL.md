# User Manual — DroneOps Pakistan

**Intelligent Drone Mission Planning and Execution Management System for the Pakistani Context**
Group 9: Abdul Hadi · Nouman Arshad · Hassan Irfan — SCD + SQE labs

DroneOps Pakistan is a **civilian, simulation-only** web app for planning and simulating drone missions such as flood/disaster assessment, agriculture survey, infrastructure inspection, environmental monitoring, and search-and-rescue assessment. It does **not** control real drones. The drone recommendation feature is transparent rule-based scoring, not AI.

This manual covers installing and running the system on your own computer (the verified setup), logging in, using each module, what each role can do, and fixing the problems that actually occur during demos.

---

## 1. Prerequisites

Install these once:

| Software | Why | Check it works |
|---|---|---|
| Python 3.11+ | Runs the FastAPI backend | `python --version` |
| Node.js 18+ (includes npm) | Runs the React frontend | `node --version` and `npm --version` |
| A modern browser (Chrome/Edge/Firefox) | Opens the app | — |
| VS Code (recommended) | Terminals + editing; this manual uses VS Code terminal commands | — |
| Internet (only for map tiles) | OpenStreetMap background in Planner/Simulator. Without it the map is blank but manual coordinates and all calculations still work | — |

You do **not** need Docker or PostgreSQL for the verified local setup — the app uses SQLite by default. (A PostgreSQL 16 Docker configuration exists in the project but is not the verified path; ignore it unless your instructor asks.)

---

## 2. Install and Run

You will run **two servers at the same time**, each in its own terminal:

- **Backend** (FastAPI) on port **8000**
- **Frontend** (Vite) on port **5173**

> ⚠️ A terminal that is running a server is busy — it cannot accept new commands. Whenever you need another command while a server is running, open a **new terminal** with the `+` button in VS Code's terminal panel. Do not type into a running server's terminal.

### 2.1 Open the project

1. Unzip the project (if you received a zip) and open the project folder in VS Code (**File → Open Folder**). The correct folder is the one containing `backend`, `frontend`, and `docs` side by side.
2. Open a terminal: **Terminal → New Terminal**.

### 2.2 Backend — install, seed, run (Terminal 1)

```powershell
cd backend
pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload --port 8000
```

Notes:

- `pip install` is needed only the first time (or after dependencies change).
- `python -m app.seed` creates the demo users and demo drones. It is safe to run again — existing records are detected and skipped, never duplicated or overwritten.
- Always use **`python -m uvicorn ...`**, not bare `uvicorn ...`. On many Windows machines `uvicorn` is not on the PATH and the bare command fails with "not recognized"; `python -m uvicorn` always works.
- Leave this terminal running. You should see Uvicorn report it is running on `http://127.0.0.1:8000`. Do not close it during use.

### 2.3 Frontend — install and run (Terminal 2)

Click `+` to open a **second** terminal (the first is busy running the backend), then:

```powershell
cd frontend
npm install
npm run dev
```

Notes:

- `npm install` is needed only the first time.
- Use **plain `npm run dev` only**. Port 5173 is already set in `vite.config.js`. Do **not** append `--port 5173` — that previously made Vite treat `5173` as a folder name and serve 404 errors.
- Vite prints a **Local:** line, normally `Local: http://localhost:5173/`. If port 5173 was busy, Vite picks another port and the Local line shows it — **always open the address from the Local line**, not from memory.
- Leave this terminal running too.

### 2.4 Open the app

| What | Address |
|---|---|
| **The app** | The **Local:** address from the frontend terminal, normally http://localhost:5173 |
| API documentation (Swagger) | http://localhost:8000/docs |
| API health check | http://localhost:8000/api/health — should show `{"status":"ok",...}` |

If the health check works but the app does not load, the frontend terminal is the problem; if neither works, the backend terminal is. See Troubleshooting (§6).

### 2.5 Stopping

Click into each server terminal and press `Ctrl+C`. Stop the frontend and backend separately. Your data stays in the database file and is there next time you start.

---

## 3. Demo Logins

Seeded by `python -m app.seed`. These are ordinary editable database records for the class demo — not production accounts.

| Role | Email | Password | Typical use |
|---|---|---|---|
| **Admin** | `admin@droneops.pk` | `Admin@123` | Everything, including fleet and user management |
| **Planner** | `planner@droneops.pk` | `Planner@123` | Create/plan/assign missions, scenarios, quality records |
| **Operator** | `operator@droneops.pk` | `Operator@123` | View everything, run recommendations, fly the simulator |

The seed also creates four demo drones — **D-001** Surveyor One (available), **D-002** Rescue Lifeline (available, low battery), **D-003** Glacier Watcher (maintenance), **D-004** Crop Scout (available) — so recommendation and alerts have something interesting to show immediately. If you created your own drones earlier (e.g. D-01, D-02, D-03) and the seeded D-001…D-004 also appear, that is expected: seeding adds records, it does not delete yours.

---

## 4. Using the Modules

Work through them in this order for a full demo journey: **Fleet → Missions → Planner → Recommendation → assign/schedule → Simulator → Dashboard/Analytics → Quality Center**. The Scenario Lab can be shown any time after Fleet.

### 4.1 Dashboard

The home screen after login. Everything is computed live from the database:

- Fleet counts (available / in mission / maintenance / inactive) and mission counts by status.
- Completion % (completed vs failed finished missions) and fleet utilisation %.
- **Alerts:** low-battery drones (below 25%) and maintenance alerts (drone in maintenance, or maintenance overdue). With fresh seed data you should see D-002's low battery and D-003's maintenance.
- Recent missions list.

Try it: add a drone in Fleet, come back — the numbers move. Nothing on this page is hard-coded.

### 4.2 Fleet

- **Search** by code/name/model and **filter** by status. Tick "include inactive" to see deactivated drones.
- **Add drone** (Admin only): code (unique, e.g. `D-005`), name, model, battery %, battery health %, max flight minutes, payload capacity kg, status. Invalid values (battery over 100, duplicate code, …) are rejected with an explanation.
- **Edit** a drone (Admin) — for example raise D-002's battery after "charging" it, then watch the dashboard alert clear.
- **Maintenance** (Admin adds; everyone views): record what was done and optionally the next due date. An overdue next-due date makes the drone ineligible for recommendation and raises a dashboard alert.
- **Deactivate** (Admin): the drone disappears from normal lists and can no longer be assigned, but its history is kept. This is a soft delete — records are never destroyed.

### 4.3 Missions

- **Create mission** (Admin/Planner): title, category (agriculture, flood assessment, infrastructure inspection, environmental monitoring, search and rescue), description, priority, altitude, speed, battery reserve %, and an optional scheduled start/end window.
- **Search/filter** by text, status, and category. **Duplicate** copies a mission and its waypoints into a fresh "… (copy)" mission — the fastest way to retry a failed/aborted mission.
- **Lifecycle:** a mission moves `created → validated → assigned → scheduled → running → completed/failed`, and can be `cancelled` before it runs. Buttons only offer legal next steps; the backend rejects anything else. Final states (completed/failed/cancelled) cannot be edited or moved.
- **Assign drone:** only after the mission is **validated**, and only a drone whose status is **available** can be assigned — in-mission, maintenance, or inactive drones are refused with the reason. You may also pick an operator. If the drone is already booked for another mission overlapping your scheduled window, assignment is refused and names the conflicting mission.
- **Schedule:** set a scheduled start (and end after start) before moving to `scheduled`. Important: the scheduled window is only a **booking window** — when the end time passes, the mission does **not** complete by itself. Completion is confirmed by the operator, or happens in the Simulator when the simulated route finishes.
- **Events:** each mission keeps a timestamped history (created, assigned, transitions, simulation events) — open it to show the audit trail.

### 4.4 Mission Planner

Open a mission in the Planner to design its route:

1. **Add waypoints** — click on the map, or type latitude/longitude manually (manual entry works even if map tiles don't load). There is no limit on the number of waypoints. At least **2** are needed (start + destination).
2. **Reorder** waypoints with the up/down controls; **edit** or **delete** individual points. Sequence numbers renumber automatically.
3. Tick **return to start** if the drone should fly back to waypoint 1 (the return leg counts in distance and battery).
4. **Calculate:** you get total distance (km), duration at the mission's speed, battery required %, remaining battery, and a **GO / NO-GO** verdict. NO-GO always explains itself with numbers — e.g. "needs 62%, drone has 55% with a 20% reserve" — so you know whether to shorten the route, lower the reserve, or pick another drone.
5. Calculating with a busy drone (in mission/maintenance) is allowed as a **what-if**, but a warning tells you it cannot actually be assigned until it is available.

### 4.5 Recommendation

In the Planner, open the recommendation panel and (optionally) enter a required payload, then run it:

- Every drone in the fleet is evaluated. Eligible drones are **ranked by score out of 100**: 55% battery safety margin + 20% battery health + 25% endurance headroom. The panel shows each score's components and strengths ("returns with 41% battery, 21% above reserve").
- Ineligible drones are listed separately with the exact rejection reason: in mission, in maintenance, battery too low for this route + reserve, payload too small, already booked in that window, maintenance overdue, and so on. Warnings (maintenance due within 7 days, low battery health) are shown without rejecting the drone.
- Pick the best drone and assign it from the Missions page (assignment re-checks availability at that moment, so a drone that just became busy is still refused).
- This is **rule-based scoring with published weights — not AI**. If your instructor asks, the weights and gates are documented in `DESIGN.md` §6.

### 4.6 Scenario Lab

For "what if disaster strikes here, here, and here?" questions — fully dynamic, nothing pre-baked:

1. **Create a scenario** (Admin/Planner): title, description, category.
2. **Add locations:** name, coordinates, priority (critical/high/normal/low), and on-site estimated minutes (time spent assessing that location).
3. **Set parameters:** battery reserve, required payload, speed, altitude, and optionally a base location (if you skip the base, the first location acts as base).
4. **Analyze:** locations are served in priority order. Each is modelled as base → location → base plus on-site time. The best eligible drone is proposed per location using the same gates and scoring as Recommendation, and **a drone used for one location is not reused for another in the same run**. Locations nobody can cover say why.
5. **Rerun freely:** change the fleet (charge a battery, finish maintenance), analyze again — every run is kept in the **history** so you can compare before/after. Analysis is a what-if only: it never changes drone or mission status.

### 4.7 Simulator

Fly a mission in 2D before anyone trusts the plan:

1. Preconditions: mission is **scheduled**, has an **assigned available drone**, at least **2 waypoints**, and the planner verdict is **GO**. If Start is refused, the message tells you exactly which condition failed.
2. **Start:** the drone animates along the route; progress %, current waypoint, and battery remaining update live. The mission becomes `running` and the drone shows `in_mission` in Fleet — it cannot be assigned elsewhere meanwhile.
3. **Pause / Resume** freeze and continue the flight. Progress cannot go backwards.
4. **Complete** (automatic when the route finishes, or confirmed by you): mission → `completed`, drone → `available`, and the drone's battery in Fleet is updated to the simulated remaining charge. Compare it with the planner's prediction.
5. **Abort:** mission → `failed`, drone → `available` with battery at the abort point, reason recorded. To retry, duplicate the mission and run the copy.
6. Any logged-in role (Admin/Planner/Operator) can control the simulator; you must be logged in.

### 4.8 Analytics and PDF Report

- **Filter** by date range, drone, category, and status; charts and tables (missions by status/category, per-drone figures, maintenance, average battery/duration) recompute from only the matching records. Averages name their source and sample count so figures are never presented without provenance.
- **Download PDF:** generates a real A4 report from the same filtered records — summary figures plus the mission table (latest 50). If no missions match your filters, the PDF says so instead of erroring.

### 4.9 Quality Center

The SQE evidence module — test management inside the product:

- **Test cases** (Admin/Planner create/edit): code, title, module, requirement reference (e.g. `REQ-MISS-03`), preconditions, steps, expected result, priority, and source — **manual** and **automated** records are always kept separate.
- **Record a run:** after actually performing a test, record passed/failed/**blocked** with the actual result and your name. Blocked means "could not execute" and is reported separately — it is not counted as a pass or a fail. The system never records a manual verdict for you.
- **Defects:** log defects with severity (critical/major/minor/trivial), found-in, root cause, and fix; move them `open → fixed → closed` (or `reopened`). The six real defects from the project's defect register are seeded as closed history.
- **Metrics:** pass rate (overall and manual vs automated), defect closure rate, open critical/major count, and requirement coverage (share of test cases carrying a requirement reference, plus which references are covered).

---

## 5. Roles — Who Can Do What

Permissions are enforced by the backend, not just hidden buttons. If your role cannot do something, the API returns `403` even if you craft the request manually.

| Action | Admin | Planner | Operator |
|---|:---:|:---:|:---:|
| View dashboard, fleet, missions, planner, scenarios, analytics, quality | ✅ | ✅ | ✅ |
| Run plan calculation and recommendation | ✅ | ✅ | ✅ |
| Control simulator (start/pause/resume/complete/abort) | ✅ | ✅ | ✅ |
| Record a test run in Quality Center | ✅ | ✅ | ✅ |
| Create/edit/duplicate/assign/schedule missions | ✅ | ✅ | ❌ |
| Add/edit/reorder waypoints | ✅ | ✅ | ❌ |
| Create/edit scenarios, locations, parameters; analyze | ✅ | ✅ | ❌ |
| Create/edit test cases and defects | ✅ | ✅ | ❌ |
| See user directory (pick an operator) | ✅ | ✅ | ❌ |
| Create/edit/deactivate drones, add maintenance | ✅ | ❌ | ❌ |
| Manage user accounts (via API / Swagger UI) | ✅ | ❌ | ❌ |

User account management currently lives in the API (`/api/users`, easiest through http://localhost:8000/docs while logged in as Admin) rather than a dedicated page.

---

## 6. Troubleshooting

### "The page won't load" / connection refused

Connection refused means a server is not running, or you opened the wrong port.

1. Check both terminals are still running (backend shows Uvicorn on port 8000; frontend shows the Local line). A closed terminal = stopped server. Restart with the commands in §2.
2. Open the exact **Local:** address from the frontend terminal. If Vite moved to another port (5174, 5175…) because 5173 was busy, `localhost:5173` will not answer — the Local line is the truth.
3. Test the backend directly: http://localhost:8000/api/health should return `{"status":"ok",...}`. If that fails, fix the backend terminal first.

### Port already in use

Another copy of the server is probably still running (often in a forgotten terminal). Either use that running copy, or stop it (`Ctrl+C` in its terminal) and start again. For the frontend, Vite automatically tries the next port — just read the new **Local:** line and use that address. Never force it with `npm run dev -- --port 5173`.

### I typed a command and nothing happened / it typed into server logs

That terminal is busy running a server and cannot take commands. Open a new terminal with the **`+`** button and type there. Keep one terminal per server, plus extra terminals for commands.

### `uvicorn` is not recognized

Use `python -m uvicorn app.main:app --reload --port 8000`. Bare `uvicorn` is not on the PATH on many Windows setups; the `python -m` form always works.

### The app shows an old version / a page looks like a placeholder

1. Hard-refresh the browser: **Ctrl+F5**.
2. Check the version badge in the app to confirm you are looking at the current build.
3. Make sure you are not running an old copy of the project. A common trap: unzipping creates a nested folder like `Downloads\droneops-pakistan\droneops-pakistan` — if you edited/updated one copy but run the other, nothing changes. In VS Code, confirm the opened folder contains `backend`, `frontend`, and `docs`, and that your terminals `cd` inside that same copy.
4. If you updated files while servers were running, restart both terminals (`Ctrl+C`, then the §2 commands) and hard-refresh.

### Map is blank / grey

Map tiles come from OpenStreetMap over the internet. Check your connection; in a lab without internet the background stays blank but everything else works — add waypoints by typing latitude/longitude manually, and all distance/battery calculations, recommendation, and simulation still function.

### Demo drones appeared next to my own drones

Expected. `python -m app.seed` (and the backend starter) adds D-001…D-004 if they don't exist; it never deletes or overwrites your records (e.g. your D-01…D-03). Deactivate any you don't want (Admin, Fleet page) — history is preserved.

### Login fails with the demo accounts

1. Make sure the backend is running (health check above).
2. Run the seed once: in a new terminal, `cd backend` then `python -m app.seed`. It prints `created …` or `exists …` per account.
3. Check for typos — passwords are case-sensitive: `Admin@123`, `Planner@123`, `Operator@123`.

### "Drone cannot be assigned" / Start refused / NO-GO

These are the safety rules working, and the message names the reason: drone not `available` (in mission/maintenance/inactive), overlapping booking, route under 2 waypoints, battery insufficient for route + reserve, mission not yet validated/scheduled. Fix the named cause — charge/edit the drone, finish the other mission, shorten the route, lower the reserve, or pick the recommended drone — and retry.

### Data disappeared?

Data lives in the backend's database file and survives restarts. If everything looks empty, you are probably running a different copy of the project (see the nested-folder trap above) or a fresh database was created in a new location. Check which folder your backend terminal is running from.

---

## 7. Quick Demo Script (5 minutes)

1. Log in as **Planner**. Dashboard: point out live counts and the low-battery/maintenance alerts.
2. **Missions:** create "Lahore Flood Assessment", validate it.
3. **Planner:** add 3 waypoints, calculate → GO with numbers. Run **Recommendation** → best drone ranked, others rejected with reasons.
4. Assign the best drone + operator, schedule the mission.
5. **Simulator:** start, pause/resume, let it complete. Show Fleet: drone available again, battery reduced as predicted.
6. **Analytics:** filter to flood assessment, download the PDF.
7. **Scenario Lab:** analyze a pre-made scenario, rerun after editing a drone, show history.
8. **Quality Center:** metrics, a manual test case, the closed defect history.
9. Log in as **Operator** and show that mission creation is refused (`403` enforced by backend), while the simulator still works.

---

## 8. Honest Limitations

- Simulation only: no real drone control, telemetry, weather, or wind modelling; battery/distance figures use a stated linear model (see `DESIGN.md` §6).
- Recommendation is rule-based scoring (55/20/25), not AI.
- Verified setup is local SQLite on one laptop. PostgreSQL/Docker configuration is included but not verified on the team laptop; there is no cloud deployment.
- No password-reset flow — if a demo password is changed and forgotten, an Admin can reset it via the API, or the database can be reseeded.
- Map tiles need internet; core logic works offline with manual coordinates.

*Related documents: `SRS.md` (requirements), `DESIGN.md` (design), `../sqe/TEST-REPORT.md` (test evidence).*
