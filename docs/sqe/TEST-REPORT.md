# DroneOps Pakistan — Software Test Report

Step 10 (Full Testing), 2026-12-23. Group 9: Abdul Hadi, Nouman Arshad,
Hassan Irfan. Civilian, simulation-only system.

## Scope

All nine modules plus Scenario Lab: Auth/RBAC, Fleet, Missions,
Planner, Recommendation, Scenario Lab, Simulator, Dashboard/Analytics/
PDF, Quality Center. Backend: Python/FastAPI/SQLAlchemy (SQLite local,
PostgreSQL intended via Docker Compose). Frontend: React/Vite/Tailwind.

## Test levels

| Level | Where | Status |
|---|---|---|
| Unit / service | `backend/tests/` per-module suites (planner math, recommendation scoring, scenario assignment, analytics math, quality metrics) | Executed |
| API / integration | FastAPI TestClient suites + `test_integration_flow.py` full journeys across modules | Executed |
| Boundary | `test_boundary.py` — exact edges and one step beyond (battery/health 0/100/−1/101, lat/lng ±90/±180, reserve 0/90/91, waypoint count 0/1/2, payload equal vs above, overlap adjacency, final-state transitions) | Executed 2026-12-23 |
| Security | `test_security.py` — no-token 401 on every module, garbage/tampered/expired token, operator/planner RBAC denials, wrong password, SQL-injection strings in login and search | Executed 2026-12-23 |
| Performance smoke | `test_performance_smoke.py` — 50 drones + 50 missions, dashboard/analytics/list/recommendation timings, generous 2 s bound | Executed 2026-12-23 |
| System / manual | Nouman's laptop verification of Steps 0–10 with screenshots in `docs/sqe/evidence/` | Executed |
| E2E (browser) | `tests/e2e/happy-path.spec.js` (Playwright) | **Prepared, not yet executed** |
| CI | `.github/workflows/tests.yml` (pytest+coverage, frontend build) | **File prepared; has not run** (project not yet pushed to GitHub) |
| API exploration | `docs/postman/DroneOps-Pakistan.postman_collection.json` (44 requests, 9 folders) | Prepared for manual/demo use |
| Usability | Manual use by the team throughout; defects DEF-003/005/006 came from real user testing. No formal usability study or accessibility audit yet. | Partial |

## Actual results (executed runs only)

| Date | Run | Result |
|---|---|---|
| 2026-12-19 | Backend suite through Step 4 | 27 passed |
| 2026-12-22 | Step 5 Recommendation, Nouman's laptop | 35 passed, 90% coverage |
| 2026-12-22 | Step 6 Scenario Lab, Nouman's laptop | 41 passed, 89% coverage |
| 2026-12-22 | Step 7 Simulator, Nouman's laptop | 45 passed, 90% coverage |
| 2026-12-22 | Step 8 Analytics/PDF, Nouman's laptop | 51 passed, 90% coverage |
| 2026-12-22/23 | Step 9 Quality Center, Nouman's laptop | 56 passed, 91% coverage |
| 2026-12-23 | Step 10 full suite on build machine (+21 new: boundary 9, security 8, integration 2, performance 2) | **77 passed, 91% coverage** (2167 statements) |
| 2026-12-23 | Step 10 full suite, Nouman's laptop | **77 passed, 91% coverage — Step 10 verified on his laptop** (security suite 8 passed and performance smoke 2 passed individually on the laptop; screenshots in `evidence/step10/`) |
| 2026-12-23 | Frontend production build | Succeeded (823 kB JS, chunk-size warning only) |

Final numbers: **77 passed, 91% coverage, verified on Nouman's laptop
2026-12-23.**

Performance smoke actual timings (2026-12-23, this machine, 50 drones /
50 missions, bound 2000 ms each): dashboard 75.8 ms, analytics 15.6 ms,
drone list 12.7 ms, mission list 42.4 ms, recommendation over 50+
drones 33.7 ms. Full output: `evidence/step10/2026-12-23-performance-smoke.txt`.

Coverage by service (2026-12-23): analytics 97%, auth 100%, fleet 98%,
missions 84%, planner 84%, quality 87%, recommendation 94%, scenario
90%, simulator 92%. Total 91%.

## Defects

6 real defects found, fixed, regression-tested and closed — see
`DEFECT-REGISTER.md` and the Quality Center in the app. Three were
found by Nouman's manual testing (DEF-003 in-mission drone assignable,
DEF-005 planner route never wired, DEF-006 busy-drone calculate without
warning). Defect closure rate: 6/6 = 100%. No new defect was exposed by
the Step 10 suites; no application code was changed for Step 10 except
the dashboard step badge.

## Limitations (honest)

- Playwright E2E is prepared but **not executed**; browser-level
  verification so far is manual (screenshots in the evidence pack).
- GitHub Actions workflow is a prepared file; **CI has not run**.
- Performance testing is a smoke bound, not load/stress testing; no
  concurrent-user or soak test has been done.
- Local verification uses SQLite; PostgreSQL is configured
  (Docker Compose) but not yet verified on the team's laptops.
- No formal usability/accessibility evaluation (e.g. Lighthouse/WAVE)
  has been performed yet.
- All flight behaviour is simulated; no real drone, airspace, or
  telemetry integration exists or is claimed.
