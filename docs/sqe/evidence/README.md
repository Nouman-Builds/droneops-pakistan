# SQE Evidence Pack — DroneOps Pakistan

Rule (agreed 2026-12-22): every item here is real captured output from an
actual run, dated. Nothing is generated or reconstructed after the fact.
Before/after pairs are captured as work happens.

## Step 5 — Recommendation Engine

- **Before (Step 4 state, verified on Nouman's laptop 2026-12-20):**
  Mission Planner could calculate feasibility for one manually chosen
  drone only, including a busy drone with no warning (defect caught by
  Nouman: "in mission drone kaise calculate kr skta?"). No automatic
  drone selection existed.
- **Change:** rule-based recommendation service (battery margin 55%,
  battery health 20%, endurance headroom 25%), unsuitable drones
  rejected with reasons, planner what-if warning for non-available drones.
- **Before evidence — Nouman's laptop, 2026-12-22:**
  `python -m pytest -q` → **27 passed**, 7 warnings in 21.99s.

  ![Before: pytest on Nouman's laptop, 27 passed](step5/before-pytest-laptop-27-passed.png)

  `python -m pytest -q --cov=app --cov-report=term` → **27 passed,
  TOTAL coverage 90%** (1007 statements, 102 missed).

  ![Before: coverage on Nouman's laptop, 90%](step5/before-coverage-laptop-90.png)

  `npm run build` → **1578 modules transformed, built in 7.27s**.

  ![Before: frontend build on Nouman's laptop](step5/before-build-laptop.png)

  FastAPI docs at `localhost:8000/docs` (health, auth & users, fleet,
  missions, planner — no recommendation endpoints yet).

  ![Before: API docs on Nouman's laptop](step5/before-api-docs-laptop.png)

  Command Dashboard on Nouman's laptop: "Step 4 complete", API connected.

  ![Before: dashboard on Nouman's laptop](step5/before-dashboard-laptop.png)

  Fleet on Nouman's laptop: D-01 Nouman (Available, 90%) and
  D-03 Hadi (In Mission, 98%). D-02 was removed by Nouman earlier.

  ![Before: fleet on Nouman's laptop](step5/before-fleet-laptop.png)

  Missions on Nouman's laptop: Lahore Flood Assessment (copy) Created
  with 5 waypoints, reserve 20%; original Lahore Flood Assessment
  Completed with D-01.

  ![Before: missions on Nouman's laptop](step5/before-missions-laptop.png)

  Mission Planner on Nouman's laptop: Lahore copy, 5 waypoints,
  D-01 selected manually. GO — Mission Feasible: 15.559 km, 20.75 min,
  battery needed 54.59%, remaining 35.41% after 20% reserve.
  No automatic recommendation existed at this point.

  ![Before: planner map on Nouman's laptop](step5/before-planner-laptop.png)

  ![Before: planner GO panel on Nouman's laptop](step5/before-planner-go-laptop.png)

- **After (captured 2026-12-22):**
  - `step5/2026-12-22-pytest-coverage.txt` — 35 passed, 90% total coverage
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step5/2026-12-22-frontend-build.txt` — production build succeeded,
    1578 modules (`npm run build`)
  - Laptop verification by Nouman (2026-12-22): Best Drone
    Recommendation panel live in Mission Planner on his laptop.

    ![After: recommendation panel on Nouman's laptop](step5/after-recommendation-panel-laptop.png)

    Recommendation result on Nouman's laptop (Lahore copy, 15.559 km):
    **Best drone D-01 Nouman, score 41.0/100**, returns with 35.4%
    battery (15.4% above reserve), 1 of 3 drones eligible.
    D-02 Hassan Rejected (deactivated/inactive, battery insufficient).
    D-03 Hadi Rejected (in mission).

    ![After: recommendation result on Nouman's laptop](step5/after-recommendation-result-laptop.png)

    After quality run on Nouman's laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **35 passed, TOTAL coverage 90%** (1118 statements),
    recommendation_service.py 91%.

    ![After: pytest + coverage on Nouman's laptop, 35 passed](step5/after-pytest-coverage-laptop-35-passed.png)

  **Before → After (Nouman's laptop, 2026-12-22):**
  tests 27 passed → 35 passed (+8 new), coverage 90% → 90% maintained
  while code grew 1007 → 1118 statements, manual drone choice →
  automatic recommendation with rejection reasons.

## Earlier steps (Steps 0–4)

Compiled from real records, not reconstructed outputs:
- `../DEFECT-REGISTER.md` — 6 real defects, root cause, fix, regression test.
- `../../DEVELOPMENT_CHECKLIST.md` — dated test executions per step.

## Step 6 — Scenario Lab

- **Before (Step 5 state, verified on Nouman's laptop 2026-12-22):**
  35 passed, 90% coverage on his laptop; the Scenario Lab sidebar entry
  showed the placeholder — no dynamic scenario builder existed.
- **Change:** dynamic scenario CRUD, locations (name/lat/lng/priority/
  on-site duration), parameters (reserve, payload, speed, altitude,
  optional base), priority-ordered analysis (base -> location -> base
  round trip + on-site time, Step 5 scoring/gates, no double assignment
  in one run, rejection reasons), every run preserved as
  result + assignments for rerun comparison. Simulation only.
- **After (captured 2026-12-22, built here; laptop verification follows below):**
  - `step6/2026-12-22-pytest-coverage.txt` — 41 passed, 89% total
    coverage, scenario_service.py 88%
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step6/2026-12-22-frontend-build.txt` — production build succeeded
    (`npm run build`)
  - Laptop verification by Nouman (2026-12-22): Command Dashboard shows
    "Step 6 complete… Scenario Lab are live", API connected.

    ![After: Step 6 dashboard on Nouman's laptop](step6/after-dashboard-step6-laptop.png)

    Scenario Lab page live on Nouman's laptop ("Step 6 — Scenario Lab"
    badge, empty state before first scenario).

    ![After: Scenario Lab page on Nouman's laptop](step6/after-scenario-lab-page-laptop.png)

    Scenario created on Nouman's laptop: "Lahore Flood Response",
    3 locations — Airport (critical), Johar Town (high), AliPark (normal).

    ![After: scenario locations on Nouman's laptop](step6/after-scenario-locations-laptop.png)

    Analysis run #1 on Nouman's laptop: 1 of 3 locations covered from
    Airport (base). Airport (critical) → D-01 assigned, score 79.8/100,
    returns 76.8%. Johar Town and AliPark Unassigned with per-drone
    rejection reasons (no double assignment, D-02 inactive, D-03 in
    mission, battery/endurance limits).

    ![After: analysis run 1 on Nouman's laptop](step6/after-analysis-run1-laptop.png)

    Previous runs history on Nouman's laptop: Run #2 and Run #1 both
    preserved with timestamps and per-location outcomes.

    ![After: run history on Nouman's laptop](step6/after-run-history-laptop.png)

    After quality run on Nouman's laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **41 passed, TOTAL coverage 89%** (1457 statements),
    scenario_service.py 88%.

    ![After: pytest + coverage on Nouman's laptop, 41 passed](step6/after-pytest-coverage-laptop-41-passed.png)

  **Before → After:** tests 35 passed → 41 passed (+6 new), coverage
  90% → 89% while code grew 1118 → 1457 statements, placeholder →
  dynamic Scenario Lab with preserved run history.

## Step 7 — 2D Flight Simulator

- **Before (Step 6 state, verified on Nouman's laptop 2026-12-22):**
  41 passed, 89% coverage on his laptop; no simulator existed. A
  mission's scheduled window alone never auto-completed it — the
  operator confirmed Complete by hand (design decision, 2026-12-19).
- **Change:** simulation execution API (start/progress/pause/resume/
  complete/abort) + animated Leaflet simulator page. Start requires a
  Scheduled mission, assigned available drone, >= 2 waypoints and a GO
  feasibility plan (NO-GO blocks with reasons). Completion happens only
  when the simulated route finishes: mission Completed, drone available,
  battery updated to simulated remaining. Abort marks the mission
  Failed and frees the drone. Operator/planner/admin may control.
- **After (captured 2026-12-22, built here; laptop verification follows below):**
  - `step7/2026-12-22-pytest-coverage.txt` — 45 passed, 90% total
    coverage, simulator_service.py 92%
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step7/2026-12-22-frontend-build.txt` — production build succeeded
    (`npm run build`)
  - Laptop verification by Nouman (2026-12-22): update copied and
    `Select-String` confirms `<SimulatorPage user={user} />` at
    App.jsx:109 on his laptop.

    ![After: SimulatorPage verify line on Nouman's laptop](step7/after-verify-line-laptop.png)

    Command Dashboard on Nouman's laptop: "Step 7 complete… Flight
    Simulator are live", API connected.

    ![After: Step 7 dashboard on Nouman's laptop](step7/after-dashboard-step7-laptop.png)

    Simulation completed on Nouman's laptop at 20x: "Simulation
    complete — mission Completed, D-01 is available again with 35%
    battery." Progress 100%, waypoint 5/5, battery 35.4% — matching
    the Step 4 planner prediction (remaining 35.41%) for the same
    15.56 km route, validating planner/simulator consistency.

    ![After: simulation complete on Nouman's laptop](step7/after-simulation-complete-laptop.png)

    Fleet after the flight on Nouman's laptop: D-01 Available with
    battery updated 90% → 35% (amber), D-03 still In Mission at 98%.

    ![After: fleet battery after flight on Nouman's laptop](step7/after-fleet-battery-laptop.png)

    After quality run on Nouman's laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **45 passed, TOTAL coverage 90%** (1656 statements),
    simulator_service.py 92%.

    ![After: pytest + coverage on Nouman's laptop, 45 passed](step7/after-pytest-coverage-laptop-45-passed.png)

  **Before → After:** tests 41 passed → 45 passed (+4 new), coverage
  89% → 90% while code grew 1457 → 1656 statements, manual completion
  only → simulated flight that completes the mission when the route ends.

## Step 8 — Live Dashboard, Analytics & PDF

- **Before (Step 7 state, verified on Nouman's laptop 2026-12-22):**
  45 passed, 90% coverage on his laptop; Command Dashboard was static
  placeholder text ("Live KPI dashboard arrives in Step 8") and the
  Analytics sidebar entry showed the generic placeholder — no KPI,
  charts, or PDF report existed.
- **Change:** analytics API computed entirely from DB records (fleet/
  mission counts, completion % of finished missions, fleet utilization,
  low-battery <25% and maintenance/overdue alerts, recent missions,
  scenario run count); filtered analytics (date range, drone, category,
  status) with per-category/per-drone breakdowns, average duration from
  finished executions (scheduled-window fallback, source named),
  battery/distance from recorded executions, maintenance summary;
  server-side PDF report (reportlab, already in requirements.txt) from
  the same filtered records; live KPI Command Dashboard; Analytics page
  with Recharts (missions by status/category, fleet status), filters,
  per-drone table, maintenance history, PDF download with auth token.
  No hardcoded statistics.
- **After (captured 2026-12-22, built here; laptop verification follows below):**
  - `step8/2026-12-22-pytest-coverage.txt` — 51 passed, 90% total
    coverage, analytics_service.py 97%
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step8/2026-12-22-frontend-build.txt` — production build succeeded,
    2177 modules (`npm run build`)
  - Laptop verification by Nouman (2026-12-22): update copied and
    `Select-String` confirms `<AnalyticsPage user={user} />` at
    App.jsx:113 on his laptop.

    ![After: AnalyticsPage verify line on Nouman's laptop](step8/after-verify-line-laptop.png)

    Live Command Dashboard on Nouman's laptop: 3 drones (1 available,
    1 in mission, 1 inactive), fleet utilization 50%, missions
    completed 3 (100% of finished), failed 0, no low-battery or
    maintenance alerts, missions by status Completed 3 / all other
    statuses 0, 1 scenario with 3 analysis runs, recent missions list.

    ![After: live dashboard on Nouman's laptop](step8/after-live-dashboard-laptop.png)

    Analytics on Nouman's laptop: 3 missions, completion 100%,
    average duration 1.12 min (from the Step 7 execution's real
    timestamps at 20x), avg battery used 54.59% over 15.56 km —
    matching the planner's predicted 54.59% consumption. Charts:
    missions by status (Completed 3), by category (Flood Assessment
    3 completed), fleet status (Available/In mission/Inactive).

    ![After: analytics on Nouman's laptop](step8/after-analytics-laptop.png)

    Downloaded PDF report opened on Nouman's laptop: generated
    2026-12-22 from live records — drones 3/2, utilization 50%,
    missions 3, completed/failed 3/0, completion 100%, average
    duration 1.12 min, avg battery used 54.59%, total simulated
    distance 15.56 km, scenario analysis runs 3.

    ![After: PDF report on Nouman's laptop](step8/after-pdf-report-laptop.png)

    After quality run on Nouman's laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **51 passed, TOTAL coverage 90%** (1830 statements).

    ![After: pytest + coverage on Nouman's laptop, 51 passed](step8/after-pytest-coverage-laptop-51-passed.png)

  **Before → After:** tests 45 passed → 51 passed (+6 new), coverage
  90% → 90% while code grew 1656 → 1830 statements, placeholder text →
  live KPI dashboard + filtered analytics + real PDF from records.

## Step 9 — Quality Assurance Center

- **Before (Step 8 state, verified on Nouman's laptop 2026-12-22):**
  51 passed, 90% coverage on his laptop; the Quality Center sidebar entry
  showed the placeholder — defects lived only in the markdown register
  (`../DEFECT-REGISTER.md`) and test results only in terminal screenshots.
- **Change:** QA Center with real records — test case CRUD (module,
  requirement ref, preconditions, steps, expected, priority, source),
  recorded test runs (passed/failed/blocked, actual result, executed by),
  defect CRUD (severity, open/fixed/closed/reopened, found-in, root cause,
  fix, optional linked test case), metrics (pass rate of executed runs,
  per-source manual/automated split, defects by severity/status, closure
  rate, requirement coverage). RBAC: admin/planner manage cases/defects;
  operator reads and records runs. Audit logs on every change. Additive
  column migration for pre-existing databases. Seed is idempotent and
  automatic on backend startup: the 6 real register defects (closed, with
  root cause/fix) and 9 suite-level automated entries recording the actual
  2026-12-22 run (51 passed, 90%) — no per-test results invented.
- **After (captured 2026-12-22, built here; laptop verification follows below):**
  - `step9/2026-12-22-pytest-coverage.txt` — 56 passed, 90% total
    coverage, quality_service.py 87%
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step9/2026-12-22-frontend-build.txt` — production build succeeded
    (`npm run build`)
  - Laptop verification by Nouman (2026-12-22): update copied and
    `Select-String` confirms `<QualityCenterPage user={user} />` at
    App.jsx:116 on his laptop.

    ![After: QualityCenterPage verify line on Nouman's laptop](step9/after-verify-line-laptop.png)

    Quality Assurance Center live on Nouman's laptop: pass rate 100%
    (9 passed, 0 failed, 0 blocked), 9 test cases (0 manual,
    9 automated), 6 defects (0 open, 6 closed), defect closure rate
    100%, requirement coverage 100% of cases carry a ref. Automated
    suite entries labelled with the recorded 2026-12-22 run.

    ![After: Quality Center on Nouman's laptop](step9/after-quality-center-laptop.png)

    Defects table on Nouman's laptop: DEF-001…DEF-006 all Closed with
    severity, found-in, root cause and fix — including DEF-003,
    DEF-005 and DEF-006 found by Nouman in user testing.

    ![After: defects table on Nouman's laptop](step9/after-defects-table-laptop.png)

    Nouman added manual test case TC-101 (wrong-password rejection)
    in the Quality Center. After quality run on his laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **56 passed, TOTAL coverage 91%** (2167 statements).

    ![After: pytest + coverage on Nouman's laptop, 56 passed](step9/after-pytest-coverage-laptop-56-passed.png)

  **Before → After:** tests 51 passed → 56 passed (+5 new), coverage
  90% → 90% while code grew 1830 → 2167 statements, placeholder +
  markdown-only defects → live Quality Center with manual/automated
  separation and metrics computed from records.

## Code refactoring — before/after pairs

Added 2026-12-23 at Nouman's request. Honesty note: the original
"before" code no longer exists in the project, so each Before snippet
below is **reconstructed from the Defect Register's recorded root
cause** and labelled as such — it shows the logic as it was, not a
screenshot of the old file. Each After snippet is copied from the
current code in this repository. Behavior and test evidence for every
pair is in the step sections above and in `../DEFECT-REGISTER.md`.
The coloured code images are rendered from the snippets below in a
VS Code-style theme for readability; they are labelled Before
(reconstructed) / After (current code) and are not claimed to be
screenshots of the old files.

### DEF-003 — In-mission drone could be assigned (found by Nouman, 2026-12-19)

![Before DEF-003](refactoring/def003-before.png)

![After DEF-003](refactoring/def003-after.png)

Behavior before: D-03 Hadi showed "In Mission" in Fleet, yet Mission
Management happily assigned it to another mission. Nouman caught it:
"lekin drone 3 to already in mission h wo kasie assign ho gya?"

Before (reconstructed from recorded root cause — assignment rejected
only maintenance drones):

```python
if drone.status == DroneStatus.MAINTENANCE:
    raise MissionError("Drone is in maintenance")
# in_mission and inactive drones passed this check
```

After (current `backend/app/services/mission_service.py`, assign_drone):

```python
if drone.status != DroneStatus.AVAILABLE:
    raise MissionError(
        f"Drone {drone.code} is {drone.status.value.replace('_', ' ')} "
        "and cannot be assigned — only available drones can take a mission")
```

Refactoring: inverted the check from a denylist (reject one bad state,
forget the others) to an allowlist (accept only the one good state).
New statuses added later are safe by default. The frontend assignment
dropdown also disables non-available drones.
Regression test: `test_in_mission_drone_cannot_be_assigned`.
Verified on Nouman's laptop 2026-12-19; the same rule later powers
Recommendation rejection (Step 5) and Scenario Lab (Step 6).

### DEF-004 — Fleet status never synced with mission lifecycle

![Before DEF-004](refactoring/def004-before.png)

![After DEF-004](refactoring/def004-after.png)

Behavior before: starting/completing a mission never changed the
drone's Fleet status, so Fleet could show "Available" for a flying
drone and "In Mission" forever after completion.

Before (reconstructed — transition changed only the mission):

```python
def transition(db, mission_id, to_status, actor):
    mission.status = to_status
    db.commit()
    # drone record never touched
```

After (current `backend/app/services/mission_service.py`):

```python
def _sync_drone_status(db, mission, to_status):
    """Keep Fleet status honest: running mission => drone in_mission;
    completed/failed => drone available again (unless since put in
    maintenance/inactive by hand, which we do not override)."""
    ...
    if to_status == MissionStatus.RUNNING:
        if drone.status in (DroneStatus.MAINTENANCE, DroneStatus.INACTIVE) \
                or not drone.is_active:
            raise MissionError(...)
        drone.status = DroneStatus.IN_MISSION
    elif to_status in (MissionStatus.COMPLETED, MissionStatus.FAILED):
        if drone.status == DroneStatus.IN_MISSION:
            drone.status = DroneStatus.AVAILABLE
```

Refactoring: extracted status synchronisation into one named helper
called by every transition, instead of scattering drone updates (or
forgetting them) across callers. Assign/Schedule deliberately does
not mark the drone in mission — booked is not flying.
Regression test: `test_drone_status_syncs_with_mission_lifecycle`.
Verified on Nouman's laptop 2026-12-19, and again end-to-end in the
Step 7 Simulator flight (D-01 Available, battery 90% → 35%).

### DEF-005 — Mission Planner placeholder always rendered (found by Nouman, 2026-12-19/20)

![Before DEF-005](refactoring/def005-before.png)

![After DEF-005](refactoring/def005-after.png)

Behavior before: Mission Planner showed "This module is built in its
own step" for hours, through several update rounds, even though
PlannerPage.jsx existed in the project and was imported.

Before (reconstructed — import present, render branch missing):

```jsx
import PlannerPage from './pages/PlannerPage.jsx';
// ...render chain had no 'Mission Planner' branch,
// so the placeholder fallback always rendered
```

After (current `frontend/src/App.jsx`):

```jsx
) : page === 'Mission Planner' ? (
  <PlannerPage user={user} />
) : page === 'Scenario Lab' ? (
```

Refactoring: wired the missing route branch, and changed the release
process itself — every later step ships with a visible version badge
and a `Select-String` verify line, and the exact zip is checked for
the render branch before sending. File presence is not proof a screen
renders. Verified by Nouman's screenshot 2026-12-20 (GO feasible,
11.652 km / 15.54 min).

### DEF-006 — Busy drone could Calculate with no warning (found by Nouman, 2026-12-20)

![Before DEF-006](refactoring/def006-before.png)

![After DEF-006](refactoring/def006-after.png)

Behavior before: the planner calculated feasibility for an in-mission
drone and showed a plain GO panel. The calculation was correct as a
what-if, but nothing said so. Nouman: "in mission drone kaise
calculate kr skta?"

Before (reconstructed — plan response had no warning channel):

```python
return PlanResult(feasible=True, reasons=[], explanation=...)
# drone availability never mentioned
```

After: the planner returns an amber warning for non-available drones
("this is a what-if calculation only; it cannot be assigned until it
is available"), shown in the GO panel.
Regression test: `test_in_mission_drone_calculates_with_warning`.
Shipped in the Step 5 zip, verified on Nouman's laptop 2026-12-22.

### What this shows for SQE

Each pair follows the same cycle: defect found in real use (three of
the four by Nouman's manual testing) → root cause recorded → code
refactored (allowlist check, extracted sync helper, wired route,
warning channel) → regression test added so it cannot silently return
→ behavior re-verified on the user's laptop → evidence filed above.
Test count across the project grew 27 → 56 while coverage held at
~90–91%, which is the measurable quality trend behind these changes.

## Step 10 — Full Testing

- **Before (Step 9 state, verified on Nouman's laptop 2026-12-22/23):**
  56 passed, 91% coverage; per-module suites only — no dedicated
  boundary, security, cross-module integration, or performance tests;
  no E2E, Postman collection, CI workflow, or written test report.
- **Change:** 21 new backend tests — `test_boundary.py` (9: battery/
  health edges, coordinate extremes, reserve cap, waypoint count 0/1/2,
  empty scenario, duplicates, overlap adjacency, final-state
  transitions, payload equal vs above), `test_security.py` (8: no-token
  401 every module, garbage/tampered/expired token, operator/planner
  RBAC denials, wrong password, SQL-injection in login/search),
  `test_integration_flow.py` (2: full drone→mission→recommendation→
  simulator→analytics→quality journey; scenario rerun reflects fleet
  change), `test_performance_smoke.py` (2: 50 drones/50 missions,
  dashboard/analytics/list/recommendation under a generous 2 s bound).
  Plus Playwright E2E prepared (not executed), Postman collection
  (44 requests), GitHub Actions workflow file (not run), and
  `docs/sqe/TEST-REPORT.md`. No application defect was exposed; only
  the dashboard badge changed to Step 10.
- **After (captured 2026-12-23, built here; laptop verification follows below):**
  - `step10/2026-12-23-pytest-coverage.txt` — **77 passed, 91% total
    coverage** (2167 statements)
    (`python -m pytest -q --cov=app --cov-report=term`)
  - `step10/2026-12-23-performance-smoke.txt` — dashboard 75.8 ms,
    analytics 15.6 ms, drone list 12.7 ms, mission list 42.4 ms,
    recommendation (50+ drones) 33.7 ms; bound 2000 ms each
  - `step10/2026-12-23-frontend-build.txt` — production build succeeded
    (`npm run build`)
  - Laptop verification by Nouman (2026-12-23): update copied and
    `Select-String` confirms "Step 10 — Full Testing" badge at
    DashboardPage.jsx:46 on his laptop.

    ![After: Step 10 verify line on Nouman's laptop](step10/after-verify-line-laptop.png)

    Security tests on Nouman's laptop:
    `python -m pytest tests/test_security.py -v` → **8 passed**.

    ![After: security tests on Nouman's laptop](step10/after-security-tests-laptop.png)

    Full quality run on Nouman's laptop:
    `python -m pytest -q --cov=app --cov-report=term` →
    **77 passed, TOTAL coverage 91%** (2167 statements).

    ![After: pytest + coverage on Nouman's laptop, 77 passed](step10/after-pytest-coverage-laptop-77-passed.png)

    Performance smoke on Nouman's laptop:
    `python -m pytest tests/test_performance_smoke.py -v -s` →
    **2 passed** (all endpoints inside the 2 s bound).

    ![After: performance smoke on Nouman's laptop](step10/after-performance-smoke-laptop.png)

    Command Dashboard on Nouman's laptop with "Step 10 — Full Testing"
    badge, API connected. **Step 10 verified on his laptop 2026-12-23:**
    56 → 77 tests, coverage held at 91%.

    ![After: Step 10 dashboard on Nouman's laptop](step10/after-dashboard-step10-laptop.png)

  **Before → After:** tests 56 passed → 77 passed (+21 new), coverage
  91% → 91% maintained, per-module testing only → boundary + security
  + integration + performance levels with a written test report.
  E2E and CI are prepared, honestly not yet executed.

## Step 11 — Docs, deployment guide, demo preparation (2026-12-23)

- **Before:** documentation was scattered — Phase 0 architecture note,
  development checklist, defect register, test report and this evidence
  pack; no SRS/design/user-manual, test plan, RTM, SQE report, demo
  script, viva Q&A or deployment guide. Dashboard badge read
  "Step 10 — Full Testing".
- **Change:** complete documentation pack written from the real code,
  tests and recorded results (no new features; only the dashboard
  badge changed to "Final — Steps 0–11 complete", render branch
  unchanged and re-verified in App.jsx):
  - SCD: `docs/scd/SRS.md` (40 REQ-* requirements + NFRs),
    `docs/scd/DESIGN.md` (architecture, class diagram, ERD of all
    17 tables, 3 sequence diagrams, mission state diagram),
    `docs/scd/USER-MANUAL.md`
  - SQE: `docs/sqe/TEST-PLAN.md`, `docs/sqe/RTM.md` (all 40
    requirements traced to real test cases), `docs/sqe/SQE-REPORT.md`,
    `docs/sqe/TEST-REPORT.md` updated with final laptop-verified
    numbers (77 passed, 91%)
  - Demo/deployment: `docs/DEMO-SCRIPT.md` (10-minute instructor flow
    + backup plan), `docs/VIVA-QA.md` (25 questions),
    `docs/DEPLOYMENT.md` (local path verified; Docker/PostgreSQL path
    marked unverified on the team laptop; not deployed to cloud)
  - README final status + documentation index; checklist Step 11 entry.
- **After (captured 2026-12-23, built here — laptop confirmation of the
  final package pending):**
  - `step11/2026-12-23-pytest-coverage.txt` — **77 passed, 91% total
    coverage** (2167 statements), unchanged after Step 11
  - `step11/2026-12-23-frontend-build.txt` — production build succeeded
    (823 kB JS, chunk-size warning only)

  **Before → After:** scattered notes → complete SCD + SQE + demo
  documentation pack with full requirement traceability; application
  behaviour unchanged (77 passed, 91% before and after). No screenshots
  were fabricated for this step. Final package verified on Nouman's
  laptop 2026-12-23: verify line at DashboardPage.jsx:46 and the
  "Final — Steps 0–11 complete" dashboard, API connected.

  ![After: Step 11 verify line on Nouman's laptop](step11/after-verify-line-laptop.png)

  ![After: Final dashboard on Nouman's laptop](step11/after-final-dashboard-laptop.png)

**Project complete: Steps 0–11 verified on Nouman's laptop,
77 tests passed, 91% coverage, 6 defects closed.**

## Live refactoring session — 2026-12-23 (Nouman's own screenshots)

Behavior-preserving refactoring done live on Nouman's laptop in
`backend/app/services/mission_service.py`: docstrings added
(MissionError, _event, _audit), type hints added, and the assignment
query extracted from `to_out` into a named helper `_assignment_of`
(Extract Method). Sequence captured by Nouman in VS Code:

1. Before code (lines 1–27, coloured VS Code screenshot)
2. Before quality run: `python -m pytest -q` → **77 passed**
3. After code (refactored, same file)
4. After quality run: `python -m pytest -q` → **77 passed**

Same test result before and after is the proof that behavior did not
change while code quality improved — the definition of refactoring.

![Before code](refactoring-live/01-before-code-mission-service-laptop.png)

![Before pytest 77 passed](refactoring-live/02-before-pytest-77-passed-laptop.png)

![After code](refactoring-live/03-after-code-mission-service-laptop.png)

![After pytest 77 passed](refactoring-live/04-after-pytest-77-passed-laptop.png)

### Second file: planner_service.py (2026-12-23)

Refactoring: magic number `r = 6371.0` replaced by named constant
`EARTH_RADIUS_KM`; cryptic names (`p1`, `dphi`, `dlmb`) renamed
(`phi1`, `delta_phi`, `delta_lambda`); type hints and docstring added
to `haversine_km`. Before run 77 passed; after run **77 passed** —
behavior unchanged.

![Before code planner](refactoring-live/05-before-code-planner-service-laptop.png)

![After code planner + pytest 77 passed](refactoring-live/06-after-code-planner-pytest-77-laptop.png)

### Third file: recommendation_service.py (2026-12-23)

Refactoring: one-line WEIGHTS dict expanded with an explanatory
comment and a guard assert that weights sum to 1.0; docstring added
to `_clamp`. Before run 77 passed; after run **77 passed** —
behavior unchanged. Three files, three techniques (Extract Method,
named constant + rename, guard + documentation), each proven by the
same pytest result before and after on Nouman's laptop.

![Before code recommendation](refactoring-live/07-before-code-recommendation-service-laptop.png)

![After code recommendation + pytest 77 passed](refactoring-live/08-after-code-recommendation-pytest-77-laptop.png)

### Fourth file: FleetPage.jsx — Abdul's frontend (2026-12-23)

Refactoring: nested ternary battery colour replaced by named
threshold constants (BATTERY_GOOD/BATTERY_LOW) and an extracted
`batteryColor()` function. Frontend quality proof is the production
build: `npm run build` → built successfully after the change.

![Before code FleetPage](refactoring-live/09-before-code-fleetpage-laptop.png)

![After code FleetPage + build](refactoring-live/10-after-code-fleetpage-build-laptop.png)

### Fifth file: quality_service.py — Hassan's SQE (2026-12-23)

Refactoring: QualityError docstring, `_audit` type hints + docstring.
Before run 77 passed; after run **77 passed**.

![Before code quality](refactoring-live/11-before-code-quality-service-laptop.png)

![After code quality + pytest 77 passed](refactoring-live/12-after-code-quality-pytest-77-laptop.png)

**Live refactoring complete: 5 files — Nouman 3 (backend),
Hassan 1 (SQE), Hadi 1 (frontend) — every change proven
behavior-preserving by the same quality result before and after
on Nouman's laptop.**

**Final run check 2026-12-24 (Nouman's laptop, after refactoring
and Downloads cleanup):** backend + frontend started cleanly,
Dashboard "Final — Steps 0–11 complete" with API connected, Fleet
battery bars correct after the FleetPage refactoring (D-01 35%
amber, D-03 98% green). DroneOps Pakistan fully closed.

![Final run dashboard 2026-12-24](step11/final-run-dashboard-2026-12-24-laptop.png)

![Final run fleet 2026-12-24](step11/final-run-fleet-2026-12-24-laptop.png)
