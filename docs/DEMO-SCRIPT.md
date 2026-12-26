# Demo Script — DroneOps Pakistan

**Official title:** Intelligent Drone Mission Planning and Execution Management
System for the Pakistani Context
**Group 9:** Abdul Hadi (frontend / UI-UX) · Nouman Arshad (backend / database /
architecture) · Hassan Irfan (simulation / testing / SQE)
**Assessment:** SQE, 11–17 January 2027 — project + presentation + report.

> **Honest framing, say it once at the start:** "This is a civilian,
> simulation-only system. No real drone is connected. The recommendation engine
> is rule-based scoring, not AI. Everything you will see is read live from the
> database — we will prove that by creating new data in front of you."

---

## 1. Pre-demo checklist (30 minutes before)

Do these in order. Do not skip the login test — most demo failures are a server
that was never actually started.

- [ ] Open VS Code on the **inner** project folder:
  `C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan`
  (the nested folder from zip extraction — the outer folder is the wrong copy).
- [ ] **Terminal 1 — backend.** Open a VS Code terminal and run:
  ```powershell
  cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
  python -m uvicorn app.main:app --reload
  ```
  Wait for `Uvicorn running on http://127.0.0.1:8000`. Leave this terminal
  alone — a terminal running a server cannot take new commands.
  (`python -m uvicorn`, never bare `uvicorn` — it is not on PATH on this laptop.)
- [ ] **Terminal 2 — frontend.** Click the `+` button for a **new** terminal:
  ```powershell
  cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
  npm run dev
  ```
  Plain `npm run dev` only — port 5173 is already in `vite.config.js`; appending
  `--port 5173` breaks it. **Read the `Local:` line Vite prints** and open
  exactly that URL (normally `http://localhost:5173`). If 5173 was busy, Vite
  picks another port and the printed line is the truth.
- [ ] **Login test:** open the Local URL, log in as
  `admin@droneops.pk` / `Admin@123`. If login fails, open
  `http://localhost:8000/docs` — if that does not load, the backend terminal
  is the problem, not the browser.
- [ ] **Data check (know your starting numbers before the instructor does):**
  - Fleet shows Nouman's own drones: **D-01 Nouman** (available),
    **D-03 Hadi** (in mission), **D-02** (inactive) — plus seeded demo drones
    D-001…D-004 if seed ran. Extra demo drones are expected, not data loss.
  - Missions: **3 × Lahore Flood Assessment, all Completed.**
  - Scenario Lab: **Lahore Flood Response** (Airport / Johar Town / Ali Park),
    **3 runs** recorded.
  - Quality Center: pass rate **100%**, **6 defects, all closed**.
  - If a number differs, note the real number and say that — never recite this
    script over a different screen.
- [ ] Hard-refresh once (`Ctrl+F5`) so no stale cached page is served.
- [ ] **Backup material open in background tabs/windows:**
  - Evidence screenshots folder `docs/sqe/evidence/` (step5 … step10) open in
    File Explorer, sequenced before-then-after.
  - A **pre-downloaded analytics PDF** (download one now, keep it in Downloads).
  - `docs/sqe/DEFECT-REGISTER.md` and `docs/sqe/TEST-REPORT.md` open.
  - Postman with `docs/postman/DroneOps-Pakistan.postman_collection.json`
    imported (44 requests, 9 folders) — optional, only if already set up.
- [ ] Close notifications / chat apps, plug in the charger, set screen zoom so
  the back row can read KPI numbers.
- [ ] Decide who drives: suggested — Nouman drives backend/planner/recommendation,
  Abdul narrates UI flow, Hassan narrates simulator/scenario/quality. One driver,
  no fighting over the mouse.

**Demo logins (seeded):**

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@droneops.pk` | `Admin@123` |
| Mission Planner | `planner@droneops.pk` | `Planner@123` |
| Drone Operator | `operator@droneops.pk` | `Operator@123` |

---

## 2. The 10-minute instructor flow

Timings are targets, not a stopwatch. If a step runs long, shorten narration —
never skip the live-data proof (minutes 2–5), it is the core of the demo.

### Minute 0–1 — Login + Dashboard KPIs
1. Log out if needed, then log in live as **admin** (`admin@droneops.pk` /
   `Admin@123`). Say: "JWT login, role-based access — we will test the operator
   role at the end."
2. On **Dashboard**, point at the KPI cards and read the real numbers aloud
   (total drones, available / in-mission, missions by status, completion).
   Say: "These are computed from the database on every load — watch them change
   when we add data."

### Minute 1–2 — Fleet: add a NEW drone live (database-driven proof #1)
1. Sidebar → **Fleet Management**. Point out D-01 Nouman (available),
   D-03 Hadi (in mission), D-02 (inactive).
2. Click **Add / New Drone** and enter fresh values (use a code that cannot
   already exist — if it does, the system rejecting a duplicate is also a good
   live validation demo):
   - Code: `D-DEMO-01`
   - Name: `Demo Surveyor`
   - Model/type: any survey model name, e.g. `Quadcopter X4`
   - Battery: **90%**, battery health: **95%**
   - Max flight time: **60 min**, cruise speed: **40 km/h**
   - Max payload: **2 kg**, status: **Available**, home base: `Lahore`
3. Save. Show the new row in the fleet list and, if time allows, flip back to
   Dashboard to show the drone count increased by one. Say: "No hardcoding —
   that row was just inserted and every screen reads it."

### Minute 2–3 — Change its battery 90 → 20 (setup for a visible effect)
1. Edit **D-DEMO-01**, change battery **90% → 20%**, save.
2. Say: "Remember this drone. In two minutes the recommendation engine will
   reject or down-rank it purely because of this edit — same drone, same route,
   different database value."

### Minute 3–4 — Create a mission + Planner waypoints
1. Sidebar → **Mission Management** → **New Mission**. Enter live:
   - Title: `Demo — Lahore Flood Assessment (Live)`
   - Category: flood assessment / survey (pick the closest option)
   - Priority: **High**
   - Scheduled start: today, a time later today; end: 2 hours after start
     (end must be after start — the form enforces it).
   Save; it appears in the list as a new mission (status Draft/Created).
2. Sidebar → **Mission Planner**, select the new mission.
3. Add waypoints **two ways** to prove both input paths:
   - **Map click:** click two points on the Lahore map.
   - **Manual coordinates:** type Lahore coordinates, e.g.
     `31.5204, 74.3587` (central Lahore) and `31.4697, 74.2728` (Johar Town
     side), adding each as a waypoint.
   Aim for 3 waypoints total. Mention: "Manual coordinates are also our
   no-internet fallback if map tiles fail."

### Minute 4–5 — Calculate GO / NO-GO + Recommendation with rejections
1. Click **Calculate Route & Feasibility**. Read the panel: total distance
   (haversine), duration, battery needed, battery remaining, and the
   **GO / NO-GO** verdict with reasons.
   Reference from our own verified run: a 3-waypoint Lahore route of
   **15.559 km** needed **54.59%** battery, leaving **35.41%** — your live
   numbers will differ with your clicks; read what is on screen.
2. Click **Recommend Best Drone**. Walk the panel top to bottom:
   - **#1 ranked drone** with score /100 — explain the weights:
     **55% battery margin, 20% battery health, 25% endurance headroom**.
     Say clearly: "Rule-based scoring, not AI — every point is explainable."
   - **Rejected list with reasons:** D-03 Hadi (in mission), D-02 (inactive),
     and now **D-DEMO-01** rejected/down-ranked because its battery is 20% —
     the edit from minute 2–3 taking effect. This is database-driven proof #2.
   - Optional if asked: set required payload to `5` kg and re-run —
     small-payload drones get rejected with the reason shown.
3. Click **Use … for feasibility check** on the best drone and re-calculate to
   show a clean **GO**.

### Minute 5–6 — Validate → Assign → Schedule (state machine)
1. Back in **Mission Management**, open the demo mission and click in order:
   **✓ Validate → 🚁 Assign Drone** (choose the recommended available drone)
   **→ 🗓 Schedule**.
2. Narrate the state machine: "Order is enforced by the backend. You cannot
   assign before validating, and only `available` drones can be assigned —
   that rule exists because Nouman caught an in-mission drone being assignable
   in testing; that is defect DEF-003 in our register."
3. Note: assigning/scheduling does **not** mark the drone in-mission yet —
   it is booked, not flying. The scheduled window is a booking window; the
   operator confirms completion.

### Minute 6–7 — Simulator: fly it, watch battery land on the prediction
1. Sidebar → **Flight Simulator**, select the demo mission / assigned drone,
   start the flight.
2. Run at **20×**, then **60×** speed so it finishes inside the demo minute.
   Point at progress, position moving along the route, battery draining.
3. On completion, show: mission status **Completed**, drone back to
   **Available** in Fleet, and final battery. Say: "The planner predicted
   35.41% remaining on our reference route; the simulator finished at 35.4% —
   planner and simulator use the same battery model, so they agree. That
   consistency is tested, not hoped for."

### Minute 7–8 — Scenario Lab
1. Sidebar → **Scenario Lab**, open **Lahore Flood Response**
   (Airport / Johar Town / Ali Park), show the **3 recorded runs**.
2. Click **Analyze** (or run analysis) and read the result: which drone is
   assigned to which incident, in priority order, with **no drone double-assigned**
   and infeasible pairings rejected with reasons.
3. Say: "Multi-incident allocation under the same feasibility rules — a drone
   is never promised to two incidents at once."

### Minute 8–9 — Analytics + PDF, then Quality Center
1. Sidebar → **Analytics**. Change a filter (date range / category / status)
   and show the charts and numbers recompute from live data — including the
   demo mission you just completed. Define terms if asked: completion rate and
   fleet utilization are computed from mission/drone records, not typed in.
2. Click **Download PDF** and open the generated report briefly.
   (If the download is slow, open the pre-downloaded PDF and say so.)
3. Sidebar → **Quality Center**. Show:
   - Test pass rate **100%** — formula: `passed / (passed + failed)`;
     **Blocked** tests are excluded from the denominator because they were
     not executed.
   - **6 defects, 6 closed = 100% closure**, three found by Nouman's own
     manual testing (DEF-003, DEF-005, DEF-006).
   - Manual vs automated: automated suite is **77 tests, 91% coverage**
     (verified on Nouman's laptop, 2026-12-23); manual test cases (e.g.
     TC-101) are recorded only when a human actually ran and judged them —
     never auto-recorded.
   - Performance smoke, if asked: with 50 drones + 50 missions, dashboard
     responded in **75.8 ms**, analytics 15.6 ms, recommendation over 50+
     drones 33.7 ms (bound was 2000 ms; smoke test, not load testing).

### Minute 9–10 — Roles demo + closing
1. Log out, log in as **operator** (`operator@droneops.pk` / `Operator@123`).
2. Attempt a restricted action (e.g. add/edit a drone or change a mission) and
   show it is refused. Say: "RBAC is enforced in the backend API, not just by
   hiding buttons — the same request with an operator token gets a 403.
   Our security tests cover no-token, tampered/expired token, and role denials."
3. Log back in as admin if questions need it.
4. **Closing line:** "DroneOps Pakistan plans, checks, assigns, simulates and
   audits civilian drone missions for the Pakistani context — every number you
   saw came from the database, every rule can be explained, and every defect we
   found is in the register with its regression test. We are ready for your
   questions."

---

## 3. Backup plan

### Map tiles / internet fail
- The planner still works: add waypoints by **manual latitude/longitude entry**
  (Lahore examples in minute 3–4) and Calculate — distance/feasibility do not
  need tiles.
- Show the **evidence screenshots** in `docs/sqe/evidence/` (step5–step10,
  before-then-after) for the map/simulator screens.
- Open the **pre-downloaded PDF** instead of generating one live.
- Use the **Postman collection** (`docs/postman/`, 44 requests) to show API
  responses directly if the frontend is the problem but the backend is alive.

### Server fail — recovery commands
1. Check which terminal died. A busy terminal cannot take commands — open a
   new one with the **`+`** button instead of typing into a running server.
2. Backend restart:
   ```powershell
   cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
   python -m uvicorn app.main:app --reload
   ```
   Verify at `http://localhost:8000/docs`.
3. Frontend restart (new terminal):
   ```powershell
   cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
   npm run dev
   ```
   Open the **`Local:`** URL it prints; `Ctrl+F5` in the browser.
4. `uvicorn is not recognized` → you typed bare `uvicorn`; use
   `python -m uvicorn`. `Cannot find path ...\backend` → wrong folder;
   run `dir`, and `cd` into the inner `droneops-pakistan` folder.
5. While one teammate restarts, another narrates from the evidence screenshots
   and defect register — never stand silent in front of a dead screen.
6. Data safety: restarting does not delete the SQLite database; seeded demo
   drones D-001…D-004 appearing alongside D-01…D-03 is normal.

### What NOT to claim
- ❌ "AI-powered" — recommendation is **rule-based scoring** (55/20/25 weights).
- ❌ Real drone / telemetry / airspace integration — **simulation only**.
- ❌ "Deployed" / cloud-hosted — it runs **locally**; PostgreSQL via Docker is
  configured but **not verified on the team laptop**; SQLite is the verified path.
- ❌ E2E or CI results — Playwright E2E and the GitHub Actions workflow are
  **prepared, not run**.
- ❌ Load/stress performance — only a **performance smoke** bound was measured.
- ❌ Any number not on the screen in front of you — read live values, and if a
  number differs from this script, the screen wins.
