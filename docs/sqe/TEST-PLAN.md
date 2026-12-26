# Software Test Plan — DroneOps Pakistan

**Official project title:** Intelligent Drone Mission Planning and Execution
Management System for the Pakistani Context
**Product name:** DroneOps Pakistan
**Team:** Group 9 — Abdul Hadi (frontend / UI-UX), Nouman Arshad
(backend / database / architecture), Hassan Irfan (simulation / testing / SQE)
**Assessment:** SQE, Week 16, 11–17 January 2027 (CLO-2 / CLO-3) —
project + presentation + report covering the full SQE lifecycle.
**System nature:** Civilian, simulation-only. No real drone, airspace, or
telemetry integration exists or is claimed. The recommendation engine is
rule-based scoring, not AI/ML.

Companion documents: `RTM.md` (requirement traceability),
`TEST-REPORT.md` (executed results), `SQE-REPORT.md` (lifecycle report),
`DEFECT-REGISTER.md` (real defects), `evidence/README.md` (dated
before/after evidence pack).

## 1. Objectives

1. Verify that each of the nine modules (Dashboard, Fleet, Missions,
   Planner, Recommendation, Simulator, Analytics/PDF, RBAC/Auth, Quality
   Center) plus the dynamic Scenario Lab behaves as specified, with data
   served from the database — no hard-coded demo values in calculations.
2. Prove safety-critical domain rules with regression tests: only
   `available` drones can be assigned or recommended; overlapping bookings
   are blocked; mission lifecycle and fleet status stay in sync; battery
   feasibility is calculated, never assumed.
3. Verify backend-enforced security: JWT authentication on every module,
   role-based authorization (admin / planner / operator), and resistance
   to malformed, tampered, and expired tokens and to SQL-injection strings.
4. Establish measurable quality gates per development step (test count,
   coverage, defect closure) with real captured evidence, so quality
   claims in the SQE report are traceable to actual executions.
5. Confirm the shipped artifact works end to end on a team member's own
   laptop (manual system verification with screenshots), not only on the
   build machine — a lesson from DEF-005 (see `DEFECT-REGISTER.md`).

## 2. Scope

### In scope

- Backend API and services: auth/RBAC and user management, fleet CRUD with
  maintenance records and soft-deactivate, mission CRUD/duplicate/cancel,
  lifecycle transitions, drone/operator assignment with overlap checks,
  schedule validation, mission event/audit trail.
- Planner: waypoint CRUD/reorder, haversine distance, duration/battery
  estimation, GO/NO-GO feasibility with reasons, what-if warning for
  non-available drones.
- Recommendation: rule-based scoring (55% battery margin, 20% battery
  health, 25% endurance headroom) and rejection reasons for unsuitable
  drones.
- Scenario Lab: dynamic scenario/location/parameter CRUD, priority-ordered
  analysis with no double assignment in one run, preserved run history.
- Simulator: start guards, progress/pause/resume, completion and abort
  with fleet/battery synchronisation, authentication.
- Dashboard/Analytics: KPI counts from real records, alerts, filters,
  PDF report generation.
- Quality Center: test-case CRUD, recorded runs (passed/failed/blocked),
  defect lifecycle, pass-rate/closure/requirement-coverage metrics,
  idempotent seeding of the real defect register and recorded suite runs.
- Cross-cutting: boundary values, security negatives, a performance
  smoke bound, full cross-module integration journeys, health endpoint
  and API docs.
- Frontend: production build success and manual verification of every
  screen on Nouman's laptop (screenshots in `evidence/`).

### Out of scope (explicitly not claimed)

- Real flight, real drones, airspace/regulatory integration, live
  telemetry — the system is a civilian simulator.
- Load, stress, soak, and concurrent-user testing (only a performance
  *smoke* bound was executed; see §4).
- Formal usability study and accessibility audit (usability evidence is
  manual team use only; see §4).
- Browser E2E execution and CI execution — both are *prepared* but have
  **not been run** (see §4 and §7). No result is claimed for them.
- PostgreSQL verification on team laptops — SQLite is the verified local
  database; PostgreSQL via Docker Compose is configured and ready but
  unverified on the laptop.
- Penetration testing beyond the negative/security test cases listed.

## 3. Test levels and types

| Level / type | What it covers | Where | Status |
|---|---|---|---|
| Unit / service | Planner math (haversine, feasibility), recommendation scoring/rejection, scenario assignment, analytics math, quality metrics | `backend/tests/test_planner.py`, `test_recommendation.py`, `test_scenario_lab.py`, `test_analytics.py`, `test_quality_center.py` | Executed |
| API / integration | Every module through the FastAPI `TestClient`; full journeys across modules (drone → mission → recommendation → simulator → analytics → quality; scenario rerun reflects fleet change) | Per-module suites + `test_integration_flow.py` (2 tests) | Executed |
| Boundary | Exact edges and one step beyond: battery/health 0/100/−1/101, lat/lng ±90/±180, reserve 0/90/91, waypoint count 0/1/2, payload equal vs above, overlap adjacency (end = next start), final-state transitions, duplicate code/email | `test_boundary.py` (9 tests) | Executed 2026-12-23 |
| Security | No-token 401 on every module; garbage, tampered, and expired tokens; operator/planner RBAC denials; wrong password / unknown user; SQL-injection strings in login and search treated as text | `test_security.py` (8 tests) + RBAC cases in module suites | Executed 2026-12-23 |
| Performance smoke | 50 drones + 50 missions; dashboard, analytics, drone/mission list, recommendation timings against a generous 2000 ms bound | `test_performance_smoke.py` (2 tests) | Executed 2026-12-23 (smoke only, not load testing) |
| System / manual | Step-by-step verification of the running app on Nouman's laptop with before/after screenshots; user testing that found DEF-003, DEF-005, DEF-006 | `evidence/README.md`, Steps 5–10 folders | Executed per step |
| E2E (browser) | Playwright happy path | `tests/e2e/happy-path.spec.js` | **Prepared, not executed** |
| CI | pytest + coverage and frontend build on push | `.github/workflows/tests.yml` | **File prepared; has not run** (project not yet pushed to GitHub) |
| API exploration | Manual/demo request collection, 44 requests in 9 folders | `docs/postman/DroneOps-Pakistan.postman_collection.json` | Prepared for manual/demo use |
| Usability | Manual use by the team throughout development; three real defects came from user testing | `DEFECT-REGISTER.md` | Partial — no formal study or accessibility audit |

Test design techniques used: equivalence partitioning (valid/invalid
roles, statuses, coordinates), boundary value analysis (the boundary
suite), state-transition testing (mission lifecycle, final states,
simulator pause/resume/abort), negative testing (401/403, injection,
invalid transitions), and scenario/journey testing (integration flow).

## 4. Entry and exit criteria

### Entry criteria (per step)

- The step's feature code is complete and the backend starts locally.
- Seed data loads (`python -m app.seed`) and demo users can log in.
- Previous step's suite still passes (regression baseline) before new
  tests are added; before-state evidence (test count, coverage, screens)
  is captured first, per the SQE evidence rule agreed 2026-12-22.

### Exit criteria (per step)

- All backend tests pass (`python -m pytest -q --cov=app
  --cov-report=term`) with total coverage held at roughly 90% or above
  while code grows.
- Frontend production build succeeds (`npm run build`).
- The new screen/feature is verified running on Nouman's laptop and
  confirmed by screenshot or explicit "done" — file presence in an
  update zip is not proof (DEF-005).
- Any defect found is entered in `DEFECT-REGISTER.md` with root cause,
  fixed, covered by a regression test, and re-verified before the step
  is called complete.
- Before/after evidence is filed in `evidence/README.md` sequenced
  before-then-after, from actual runs only.

### Final exit criteria (assessment readiness)

- Full suite green on the laptop: **77 passed, 91% coverage**, verified
  2026-12-23 (Step 10).
- All 6 registered defects closed (closure rate 6/6 = 100%).
- Every requirement in `RTM.md` traced to executed tests or manual
  laptop evidence.
- Known unexecuted items (Playwright E2E, GitHub Actions CI, PostgreSQL
  on laptop) declared as limitations, not hidden.

## 5. Roles and responsibilities

| Member | Responsibility | Testing involvement |
|---|---|---|
| Abdul Hadi | Frontend and UI/UX | Screen-level manual checks of UI flows; usability feedback |
| Nouman Arshad | Backend, database, architecture | Automated backend suites; manual user testing on his laptop (found DEF-003, DEF-005, DEF-006); laptop verification of every step; evidence screenshots |
| Hassan Irfan | Simulation, testing, SQE | Simulation behaviour checks; SQE documentation and quality metrics review; test design for simulator/scenario behaviour |

A step is "verified" only after laptop confirmation; automated results
from the build machine alone are reported as built-and-tested, awaiting
laptop verification.

## 6. Tools

| Tool | Use | Status |
|---|---|---|
| pytest | Backend test runner (77 tests in 14 files under `backend/tests/`) | Executed every step |
| pytest-cov (`--cov=app`) | Statement coverage of the backend `app` package | Executed every step |
| FastAPI `TestClient` | API/integration testing without a live server | Executed |
| Postman collection | Manual API exploration/demo — 44 requests, 9 folders | Prepared |
| Playwright | Browser E2E happy path (`tests/e2e/happy-path.spec.js`) | **Prepared, not executed** |
| GitHub Actions | CI workflow: pytest + coverage, frontend build | **Prepared, not run** |
| Vite build (`npm run build`) | Frontend production-build check | Executed every step |
| Quality Center (in-app) | Test cases, recorded runs, defects, pass/closure/coverage metrics from real records | Live; seeded with the 6 real defects and 9 recorded automated suite entries from the 2026-12-22 run (51 passed then) |

## 7. Environment

- **Backend:** Python, FastAPI, SQLAlchemy. Local verified database:
  SQLite. PostgreSQL is configured via Docker Compose and ready, but has
  **not been verified on the team's laptops**; no Postgres result is
  claimed.
- **Frontend:** React + Vite + Tailwind, dev server on port 5173
  (plain `npm run dev`; the port is already in `vite.config.js`).
- **Verification machine:** Nouman's Windows laptop (VS Code terminals;
  backend via `python -m uvicorn ...` because `uvicorn` is not on PATH;
  backend and frontend run simultaneously in separate terminals).
- **Test isolation:** each test module runs against its own seeded test
  database via fixtures, so suites are repeatable and order-independent.
- **Browsers/devices:** manual verification in the laptop browser only;
  no device lab or cross-browser matrix has been executed.

## 8. Schedule — steps mapped to testing activities

Development proceeded sequence-wise, one numbered step at a time, with
testing and evidence captured as each step landed.

| Step | Dates | Testing activity | Result (actual executions) |
|---|---|---|---|
| 0 Foundation | 2026-12-19 | Health endpoint test; scaffold checks | 1 passed |
| 1 Auth/RBAC | 2026-12-19 | Login/JWT, RBAC denial, user creation tests | 7 passed (cumulative) |
| 2 Fleet | 2026-12-19 | CRUD, duplicate code, validation, RBAC, maintenance/deactivate | 13 passed |
| 3 Missions | 2026-12-19 | Lifecycle, assignment, overlap; DEF-003 found by Nouman's manual testing → fix + regression test; DEF-004 status-sync fix + regression test | 19 → 20 passed |
| 4 Planner | 2026-12-19/20 | Waypoints, haversine, feasibility; DEF-005 (route never wired) and DEF-006 (what-if warning) found by Nouman → fixes + regression tests; laptop screenshot verification (GO 11.652 km / 15.54 min) | 27 passed, 90% coverage |
| 5 Recommendation | Built 2026-12-20, verified 2026-12-22 | Scoring/rejection suite; before/after evidence pack started; laptop verification (best D-01, score 41.0/100, rejections with reasons) | 35 passed, 90% coverage |
| 6 Scenario Lab | 2026-12-22 | Scenario CRUD/assignment/no-double-assignment/history suite; laptop verification | 41 passed, 89% coverage |
| 7 Simulator | 2026-12-22 | Start guards, pause/resume, complete/abort sync; laptop flight auto-completed, battery 90% → 35% matching planner prediction | 45 passed, 90% coverage |
| 8 Dashboard/Analytics/PDF | 2026-12-22 | Exact-count, alerts, filters, real-PDF tests; laptop verification (live KPIs, PDF downloaded) | 51 passed, 90% coverage |
| 9 Quality Center | 2026-12-22/23 | Seed idempotency, CRUD, pass-rate/closure math, manual-vs-automated separation; laptop verification (pass rate 100%, closure 100%); Nouman added manual case TC-101 | 56 passed, 91% coverage (laptop) |
| 10 Full Testing | 2026-12-23 | +21 tests: boundary 9, security 8, integration 2, performance smoke 2; Postman collection (44 requests), Playwright E2E and GitHub Actions prepared (not executed); `TEST-REPORT.md` | **77 passed, 91% coverage, verified on Nouman's laptop 2026-12-23** |
| 11 Docs / deployment / demo | From 2026-12-23 | SQE documents (this plan, RTM, SQE report), user manual, demo rehearsal, planned behaviour-preserving refactoring screenshots (see `SQE-REPORT.md`) | In progress; assessment 11–17 Jan 2027 |

## 9. Test data and seeding

- `python -m app.seed` creates demo users (admin/planner/operator) and
  demo drones (D-001…D-004) so every module has realistic records.
  Seeding is idempotent: re-running it does not duplicate records
  (verified by `test_seed_is_real_and_idempotent` for the Quality
  Center seed, and by repeated laptop runs).
- The Quality Center seed contains only real history: the 6 defects from
  `DEFECT-REGISTER.md` (closed, with root cause and fix) and 9
  suite-level automated entries recording the actual 2026-12-22 run
  (51 passed). No per-test results were invented.
- Nouman added manual test case **TC-101** (wrong-password rejection) in
  the Quality Center on 2026-12-22/23. A recorded run verdict for TC-101
  is **not confirmed**, so no pass is claimed for it.
- Boundary/performance data is generated inside the tests themselves
  (e.g. 50 drones + 50 missions for the smoke bound), keeping runs
  self-contained and repeatable.
- Manual laptop data (e.g. drones D-01…D-03, Lahore Flood Assessment
  missions) is real user-created data used in screenshot evidence; it is
  labelled as such and never mixed into automated counts.

## 10. Defect management process

1. **Record:** every real defect actually found is entered in
   `DEFECT-REGISTER.md` (and mirrored in the in-app Quality Center) with
   where it was found, what happened, root cause, severity, and finder.
   No hypothetical defects are listed.
2. **Fix:** correct the root cause, not only the symptom (e.g. DEF-003
   changed a denylist check to an allowlist: only `available` drones can
   be assigned).
3. **Regression test:** add an automated test that fails on the old
   behaviour and passes on the fix, so the defect cannot silently return.
4. **Verify:** re-run the full suite and confirm the fix on Nouman's
   laptop; only then is the defect "Verified"/closed. Until laptop
   confirmation it stays "Fixed — awaiting laptop verification".
5. **Evidence:** file before/after screenshots and outputs in
   `evidence/README.md`; code-level before/after pairs are labelled
   honestly (before snippets reconstructed from the recorded root cause
   where the original code no longer exists — never passed off as old
   screenshots).

Current state: 6 defects (DEF-001…DEF-006), all closed; three
(DEF-003, DEF-005, DEF-006) were found by Nouman's manual user testing.
No new defect was exposed by the Step 10 suites.

## 11. Metrics — definitions

- **Test pass rate** = passed / (passed + failed) × 100, over recorded
  runs. **Blocked runs are excluded** from the denominator (a blocked
  run is neither a pass nor a fail) and reported separately. Manual and
  automated sources are also reported separately in the Quality Center,
  so a manual verdict is never auto-recorded from an automated run.
  Current Quality Center value: **100%** (9 recorded automated suite
  entries from the 2026-12-22 run, 51 passed then; 0 failed, 0 blocked).
- **Defect closure rate** = closed defects / total defects × 100.
  Current: 6/6 = **100%**.
- **Code coverage** = executed statements / total statements in the
  backend `app` package (`pytest --cov=app`). Current: **91%**
  (2167 statements) at 77 tests. Coverage is a completeness indicator,
  not a correctness proof; it is read together with boundary, security,
  and manual evidence.
- **Requirement coverage** = requirements traced in `RTM.md` to executed
  tests or manual evidence / total requirements. In-app, the Quality
  Center also reports the share of test cases carrying a requirement
  reference (100% at Step 9 verification).
- **Performance smoke bound:** each measured endpoint must respond in
  under 2000 ms with 50 drones + 50 missions. This is a smoke bound
  against pathological slowness, not a load-test SLA.

## 12. Risks and mitigations

| Risk | Impact | Mitigation (actual) |
|---|---|---|
| Shipped update does not render the new screen (DEF-005 pattern: imported but route never wired; stale server/cache; nested extracted folders) | Team verifies the wrong artifact; false confidence | Visible step badge per release, `Select-String` verify line on the laptop, screenshot confirmation before a step is called verified; diagnose which copy/server is running before repeating update steps |
| Domain rule missed by unit tests (DEF-003: busy drone assignable) | Unsafe/incorrect assignment in demo | Manual user testing every step; every manual catch becomes a regression test; allowlist-style checks |
| Cross-module state drift (DEF-004: fleet status not synced) | Screens contradict each other | Single status-sync helper; integration journey tests across modules |
| Correct calculation, misleading UI (DEF-006: what-if GO with no warning) | User trusts an unassignable result | Explicit what-if warning channel; usability treated as a defect class |
| Coverage held high while behaviour untested | False quality signal | Boundary + security + integration suites added at Step 10; coverage read with defect and manual evidence, not alone |
| E2E/CI prepared but never run | Browser regressions could slip through; CI claim would be false | Declared as limitations everywhere; manual laptop verification substitutes until they are executed; never reported as passed |
| SQLite-only verification; PostgreSQL unverified on laptop | Deployment database differences untested | Docker Compose Postgres kept ready; limitation declared; SQLAlchemy layer keeps dialect-specific code out of services |
| Performance smoke mistaken for load testing | Overclaiming scalability | Bound and dataset stated wherever timings are quoted (50/50, 2000 ms) |
| Evidence fabricated or reconstructed after the fact | SQE report dishonesty | Evidence rule: real captured output only, dated, before/after as work happens; reconstructed code snippets labelled as reconstructed |

## 13. Deliverables

- This test plan (`TEST-PLAN.md`).
- Requirement Traceability Matrix (`RTM.md`) — every requirement traced
  to real test function names or manual laptop evidence.
- Test report (`TEST-REPORT.md`) — executed runs, timings, coverage by
  service, limitations.
- SQE lifecycle report (`SQE-REPORT.md`) — planning, design, execution,
  defect analysis, metrics, refactoring evidence, readiness checklist.
- Defect register (`DEFECT-REGISTER.md`) — 6 real defects with root
  cause, fix, regression test, verification.
- Evidence pack (`evidence/README.md` + step folders) — dated
  before/after screenshots and command outputs, Steps 5–10, plus
  coloured code-refactoring before/after pairs.
- Automated suite (`backend/tests/`, 77 tests) and prepared artifacts:
  Postman collection (44 requests), Playwright E2E spec (not executed),
  GitHub Actions workflow (not run).
