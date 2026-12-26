# Software Quality Engineering Report — DroneOps Pakistan

**Official project title:** Intelligent Drone Mission Planning and Execution
Management System for the Pakistani Context
**Product name:** DroneOps Pakistan
**Team:** Group 9 — Abdul Hadi (frontend / UI-UX), Nouman Arshad
(backend / database / architecture), Hassan Irfan (simulation / testing / SQE)
**Assessment:** SQE, Week 16, 11–17 January 2027 (CLO-2 / CLO-3) —
project + presentation + report covering the full SQE lifecycle.
**System nature:** Civilian, simulation-only. No real drone, airspace, or
telemetry integration exists or is claimed. Recommendation is rule-based
scoring (55% battery margin, 20% battery health, 25% endurance headroom),
not AI/ML.

This report narrates the full SQE lifecycle as it actually happened:
planning, test design, execution step by step, defect analysis, metrics,
refactoring evidence, and limitations. Every number below comes from an
actual executed run. Companion documents: `TEST-PLAN.md`, `RTM.md`,
`TEST-REPORT.md`, `DEFECT-REGISTER.md`, and the dated evidence pack in
`evidence/README.md`.

## 1. Planning

The project was built sequence-wise in numbered steps (0–11), one step at
a time, each step ending only when it was implemented, tested, and
verified running on Nouman's own laptop. That rhythm shaped the quality
process from the start:

- **Quality gates per step.** A feature counted as "done" only when
  implemented + tested (`docs/DEVELOPMENT_CHECKLIST.md` rule: "No fake
  pass claims"). Each step had to keep the whole backend suite green,
  hold total coverage around 90% while code grew, pass the frontend
  production build, and be confirmed on the laptop by screenshot or
  explicit confirmation.
- **Evidence rule (agreed 2026-12-22).** Quality proof for the instructor
  must show before-refactoring error/result versus after-refactoring
  result, captured by actually running quality commands (pytest,
  coverage, build/module checks) as work proceeds, with screenshots
  sequenced before-then-after in `evidence/README.md`. Evidence is real
  captured output from actual runs, never generated or fabricated proof.
  The evidence pack is the *history* for the report and presentation;
  the in-app Analytics and Quality Center show the *current* state —
  both are kept, deliberately, because they answer different questions.
- **Defect discipline.** Only real defects actually found are recorded,
  with root cause, fix, regression test, and laptop re-verification
  before closure (see §5).
- **Honesty boundaries set in advance.** Prepared-but-unexecuted work
  (Playwright E2E, GitHub Actions CI) would be declared as such, never
  reported as passed. PostgreSQL (Docker Compose) is configured and
  ready, but local verification uses SQLite, and no Postgres result is
  claimed. Performance work is a smoke bound, not load testing.

The test plan (`TEST-PLAN.md`) records objectives, scope in/out, test
levels, entry/exit criteria, roles, tools, environment, schedule, test
data, defect process, metric definitions, risks, and deliverables. The
RTM (`RTM.md`) traces all 40 requirements (REQ-AUTH/FLEET/MISS/PLAN/REC/
SCEN/SIM/ANLY/QA/SYS) to real test function names or manual laptop
evidence: **40/40 traced**.

## 2. Test design

Tests were designed alongside each module, using standard black-box and
white-box techniques:

- **Equivalence partitioning** — valid vs invalid roles (admin/planner/
  operator), drone statuses (available / in-mission / maintenance /
  inactive), coordinates, and mission states.
- **Boundary value analysis** — a dedicated boundary suite (Step 10,
  9 tests): battery/health at 0/100 and one step beyond (−1/101),
  latitude/longitude at ±90/±180, reserve at 0/90/91 (reserve is capped
  at 90 by design — a 100% reserve can never fly), waypoint counts
  0/1/2, payload exactly equal vs above capacity, booking adjacency
  (one mission ending exactly when the next starts is *not* an overlap),
  duplicate drone code/email, empty-scenario analysis, and final-state
  transitions.
- **State-transition testing** — mission lifecycle (created → validated
  → scheduled → running → completed/failed/cancelled), invalid
  transitions rejected, final states have no outgoing transitions;
  simulator start/pause/resume/complete/abort.
- **Negative / security testing** — no-token 401 on every module,
  garbage, tampered, and expired JWTs, operator/planner RBAC denials,
  wrong password and unknown user, and SQL-injection strings in login
  and search (must never bypass authentication; treated as plain text).
- **Domain-rule testing** — the rules that make the system trustworthy:
  only `available` drones assignable/recommendable, overlap blocking,
  battery feasibility calculated from distance/duration/reserve,
  recommendation rejection reasons, scenario priority order with no
  double assignment, dashboard counts matching records exactly.
- **Integration / journey testing** — full cross-module journeys through
  the FastAPI `TestClient`: drone → mission → recommendation → simulator
  → analytics → quality metrics, and a scenario rerun that must reflect
  a fleet change.
- **Performance smoke** — 50 drones + 50 missions, five endpoints timed
  against a generous 2000 ms bound to catch pathological slowness.
- **Manual / user testing** — every step exercised by hand on Nouman's
  laptop. This was not a formality: it found three of the six defects
  (DEF-003, DEF-005, DEF-006), each of which became a regression test.
- **Prepared for later execution** — a Playwright E2E happy path and a
  GitHub Actions workflow (pytest + coverage, frontend build) exist as
  files but have **not been executed/run**; a Postman collection
  (44 requests, 9 folders) is prepared for manual API exploration/demo.

## 3. Execution, step by step

Development ran 2026-12-19 to 2026-12-23 for Steps 0–10, with Step 11
(docs/deployment/demo) following. The suite grew monotonically; no step
was declared complete on build-machine results alone.

| Step | Module / activity | Dates | Tests passed | Coverage | Laptop verification |
|---|---|---|---|---|---|
| 0 | Foundation, health endpoint | 2026-12-19 | 1 | — | Health test executed |
| 1 | Auth / RBAC (JWT, PBKDF2, backend-enforced roles) | 2026-12-19 | 7 cumulative | — | Login screen, protected app |
| 2 | Fleet CRUD + maintenance + deactivate | 2026-12-19 | 13 cumulative | — | Fleet screen in use |
| 3 | Missions: lifecycle, assignment, overlap | 2026-12-19 | 19 → 20 after DEF-003 fix | — | DEF-003 found and re-verified by Nouman |
| 4 | Map Planner: waypoints, haversine, GO/NO-GO | 2026-12-19/20 | 27 | 90% | DEF-005/006 found by Nouman; map GO 11.652 km / 15.54 min screenshot 2026-12-20 |
| 5 | Recommendation engine (rule-based 55/20/25) | Built 2026-12-20, verified 2026-12-22 | 35 | 90% | Best D-01 score 41.0/100; D-02/D-03 rejected with reasons |
| 6 | Scenario Lab (dynamic, priority, history) | 2026-12-22 | 41 | 89% | Lahore Flood Response analysed; run history preserved |
| 7 | 2D Simulator (start/pause/resume/complete/abort) | 2026-12-22 | 45 | 90% | Animated flight auto-completed; battery 90% → 35% as predicted |
| 8 | Live Dashboard, Analytics, PDF | 2026-12-22 | 51 | 90% | Live KPIs, analytics avg battery 54.59%, PDF downloaded |
| 9 | Quality Center (cases, runs, defects, metrics) | 2026-12-22/23 | 56 | 91% (laptop; 90% on build machine) | Pass rate 100%, closure 100%; manual case TC-101 added |
| 10 | Full Testing: boundary 9 + security 8 + integration 2 + performance smoke 2 | 2026-12-23 | **77** | **91%** | **77 passed, 91% verified on Nouman's laptop 2026-12-23**; security 8 passed and performance smoke 2 passed individually on the laptop |
| 11 | Docs / deployment / demo | From 2026-12-23 | — | — | SQE documents (this report, test plan, RTM), user manual, demo rehearsal in progress |

Before/after evidence for Steps 5–10 — terminal outputs and laptop
screenshots sequenced before-then-after — is filed in
`evidence/README.md` with per-step folders (`evidence/step5/` …
`evidence/step10/`). Earlier steps are evidenced by the defect register
and the dated testing log in `docs/DEVELOPMENT_CHECKLIST.md`, compiled
from real records rather than reconstructed outputs.

A design decision worth recording for the viva (2026-12-19): a mission's
scheduled window is only a booking window; the operator confirms
Complete. Auto-completion belongs to the simulator when the simulated
route finishes — never from the clock alone. The Step 7 laptop flight
confirmed exactly that behaviour.

## 4. Quality gates per step

Each step passed the same gate before the next began:

1. Full backend suite green (`python -m pytest -q --cov=app
   --cov-report=term`), test count increased by the step's new tests.
2. Total coverage held at ~90–91% while statements grew
   (1007 statements at Step 4 → 2167 at Steps 9–10), i.e. new code
   arrived with its tests, not after them.
3. Frontend production build succeeded (`npm run build`); at Step 10 the
   build produced an 823 kB JS bundle with a chunk-size warning only.
4. The new screen verified rendering and behaving on Nouman's laptop,
   confirmed by screenshot — including a visible step badge and a
   `Select-String` verify line so the exact shipped code is provable
   (process change adopted after DEF-005).
5. Defects found during the step recorded, fixed, regression-tested,
   and re-verified; before/after evidence filed.

## 5. Defect analysis

Six real defects were found during development. All six are closed
(closure rate 6/6 = 100%). Three were found by Nouman's manual user
testing — the single most effective defect-detection activity in this
project. Full detail: `DEFECT-REGISTER.md`; mirrored as records in the
in-app Quality Center.

| ID | Defect | Found by | Severity | Root cause | Fix | Regression test / verification |
|---|---|---|---|---|---|---|
| DEF-001 | Flood template route needed 137% battery | Unit test (early prototype) | Major | Template data never checked against the battery model | Template corrected; feasibility now always calculated, not assumed | Battery-feasibility tests (`test_infeasible_plan_explains_battery`, `test_battery_change_changes_feasibility`) |
| DEF-002 | No-map fallback froze dashboard when Leaflet CDN failed | Review after Nouman's report (prototype) | Major | Fallback path written but never exercised; missing method | Fallback completed and tested with map library unavailable | Fallback exercised; lesson: error paths need their own tests |
| DEF-003 | In-mission drone D-03 Hadi could be assigned to another mission | **Nouman, manual user testing, Step 3 (2026-12-19)** | Critical | Assignment checked maintenance/overlap but not current status (denylist thinking) | Allowlist: only `available` drones assignable, others rejected with a reason; frontend dropdown disables non-available drones | `test_in_mission_drone_cannot_be_assigned`; verified on Nouman's laptop 2026-12-19; same rule later powers recommendation and scenario rejection |
| DEF-004 | Fleet status never synced with mission Start/Complete | Follow-up code review, Step 3 | Major | Mission transitions did not update the drone record | Single `_sync_drone_status` helper: running → `in_mission`, completed/failed → `available`, maintenance drone cannot start; booked ≠ flying, so assign/schedule does not mark in-mission | `test_drone_status_syncs_with_mission_lifecycle`; re-verified end to end in the Step 7 simulator flight |
| DEF-005 | Mission Planner placeholder always rendered | **Nouman, manual user testing, Step 4 (2026-12-19/20)** | Critical | `PlannerPage` imported but its route branch never wired in `App.jsx`; file presence in the zip was mistaken for proof the screen worked | Route wired; release process changed — step badge + `Select-String` verify line + shipped-zip render check for every later step | Nouman's laptop screenshot 2026-12-20 (map, 3 waypoints, GO 11.652 km / 15.54 min); planner suite green |
| DEF-006 | In-mission drone could Calculate in Planner with no warning | **Nouman, manual user testing, Step 4 (2026-12-20)** | Minor (usability) | Planner calculation is a what-if feasibility check, but the UI never said so — a correct result that misleads | Amber what-if warning channel in the plan response and GO panel; assignment remains blocked | `test_in_mission_drone_calculates_with_warning`; shipped in Step 5 zip, verified on Nouman's laptop 2026-12-22 |

Analysis for the viva:

- **User testing found what unit tests missed.** DEF-003 existed because
  no test case covered "assign a busy drone"; DEF-005 because no check
  verified the shipped artifact rendered the screen; DEF-006 because
  correctness of calculation was confused with clarity of meaning. Each
  catch was treated as a real defect: acknowledged, root-caused, fixed,
  regression-tested, and recorded — never argued away.
- **Defect classes repeat across modules**, so fixes were generalised:
  the DEF-003 allowlist rule became the eligibility gate for
  recommendation (Step 5) and scenario analysis (Step 6), each with its
  own rejection-reason tests.
- **No new defect was exposed by the Step 10 suites** (boundary,
  security, integration, performance); no application code changed for
  Step 10 except the dashboard step badge. That is evidence the earlier
  gates were effective, not that the system is defect-free.

## 6. Metrics

### Test growth and coverage trend (actual executions)

| Date | Milestone | Tests passed | Coverage |
|---|---|---|---|
| 2026-12-19 | Through Step 4 (Planner) | 27 | 90% |
| 2026-12-22 | Step 5 Recommendation, Nouman's laptop | 35 | 90% |
| 2026-12-22 | Step 6 Scenario Lab, Nouman's laptop | 41 | 89% |
| 2026-12-22 | Step 7 Simulator, Nouman's laptop | 45 | 90% |
| 2026-12-22 | Step 8 Analytics/PDF, Nouman's laptop | 51 | 90% |
| 2026-12-22/23 | Step 9 Quality Center, Nouman's laptop | 56 | 91% |
| 2026-12-23 | Step 10 Full Testing, verified on Nouman's laptop | **77** | **91%** (2167 statements) |

Coverage by service at Step 10: analytics 97%, auth 100%, fleet 98%,
missions 84%, planner 84%, quality 87%, recommendation 94%, scenario
90%, simulator 92%; total 91%. Coverage is reported as a completeness
indicator alongside boundary/security/manual evidence — never as a
stand-alone correctness claim.

### Pass rate, closure, requirement coverage

- **Quality Center pass rate: 100%.** Basis, stated exactly: 9 recorded
  automated suite entries from the actual 2026-12-22 run (51 passed
  then), 0 failed, 0 blocked, as verified on Nouman's laptop at Step 9.
  Pass rate is defined as passed / (passed + failed); blocked runs are
  excluded from the denominator and counted separately (see §8).
- **Defect closure rate: 100%** (6/6 closed).
- **Requirement coverage: 40/40** requirements traced in `RTM.md` to
  executed tests or manual laptop evidence; in-app, 100% of Quality
  Center test cases carry a requirement reference (Step 9 verification).
- **Manual case TC-101** (wrong-password rejection) was added by Nouman
  in the Quality Center. Its recorded run verdict is **not confirmed**,
  so it is not counted as passed anywhere in this report.

### Performance smoke (2026-12-23)

Dataset 50 drones + 50 missions; bound 2000 ms per endpoint. Measured:
dashboard **75.8 ms**, analytics **15.6 ms**, drone list **12.7 ms**,
mission list **42.4 ms**, recommendation over 50+ drones **33.7 ms**.
Full output: `evidence/step10/2026-12-23-performance-smoke.txt`; the
smoke suite (2 tests) also passed on Nouman's laptop. This is a smoke
bound against pathological slowness — not load, stress, or concurrency
testing, and no scalability claim is made from it.

## 7. Refactoring evidence

Two kinds of refactoring evidence exist, and they are kept distinct.

### 7.1 Defect-fix refactoring pairs (filed)

`evidence/README.md` § "Code refactoring — before/after pairs" (added
2026-12-23) contains four coloured VS Code-style before/after code pairs
for DEF-003, DEF-004, DEF-005, and DEF-006
(`evidence/refactoring/def00X-before.png` / `def00X-after.png`), each
with behaviour before, root cause, the code change, and its regression
test:

- DEF-003: denylist check → allowlist (`status != AVAILABLE` rejected).
- DEF-004: scattered/forgotten drone updates → one extracted
  `_sync_drone_status` helper called by every transition.
- DEF-005: imported-but-unrouted page → wired route branch, plus a
  changed release-verification process.
- DEF-006: no warning channel → explicit what-if warning in the plan
  response and UI.

Honesty labels, as filed: these four are **bug fixes**, not pure
refactorings. The original "before" code no longer exists in the
project, so each before snippet is **reconstructed from the Defect
Register's recorded root cause and labelled as reconstructed**; each
after snippet is copied from the current code. The images are rendered
from those snippets in a VS Code-style theme for readability and are
**not** claimed to be screenshots of the old files. Behaviour evidence
for every pair (failing behaviour, fix, regression test, laptop
re-verification) is in the step sections of the evidence pack and in
`DEFECT-REGISTER.md`.

### 7.2 Planned behaviour-preserving refactoring (next)

Agreed plan (2026-12-23), to be executed after the project is complete:
Nouman sends code screenshots from the start of the codebase, the code is
refactored, and Nouman captures his own VS Code before/after screenshots,
with pytest run before and after to prove behaviour is unchanged.

The definition that will be applied, for the viva: **refactoring is a
behaviour-preserving restructuring of code** — internal structure
improves (readability, duplication, naming, separation of concerns)
while external behaviour stays identical. The proof obligation is
therefore *same results before and after*: the full pytest suite
(77 tests) and coverage run before the change and after it must produce
the same pass count and materially the same coverage, and the
before/after screenshots must be Nouman's own captures of the real code
in VS Code — not rendered or reconstructed images. Anything that changes
behaviour during that exercise is a bug fix, and will be labelled and
recorded as one, exactly as DEF-003…DEF-006 are labelled above.

## 8. Manual vs automated vs Blocked

The Quality Center keeps these categories separate by design, because
mixing them inflates quality claims:

- **Automated** results come from executed pytest suites. The 9 seeded
  automated entries record one real run at suite level (2026-12-22,
  51 passed); no per-test results were invented to fill the table. The
  current automated truth is the Step 10 run: 77 passed, 91% coverage,
  verified on the laptop 2026-12-23.
- **Manual** results come only from a human actually performing the case
  and recording a verdict. A manual verdict is never auto-recorded from
  an automated run. TC-101 is a manual case that exists; until Nouman
  records its run, it contributes no pass. Manual *user testing* during
  development (the activity that found DEF-003/005/006) is evidenced by
  the defect register and screenshots, separately from recorded manual
  test-case runs.
- **Blocked** means a run could not be executed (e.g. environment or
  dependency unavailable). Blocked is neither pass nor fail: it is
  excluded from the pass-rate denominator
  (pass rate = passed / (passed + failed)) and reported as its own
  count, so a blocked suite can never silently raise or lower the rate.
  The pass-rate math, including a recorded blocked run, is itself under
  test (`test_manual_case_crud_and_pass_rate_math`: 1 passed, 1 failed,
  1 blocked on a manual case → manual pass rate 50%, blocked counted
  separately). Current recorded blocked count: 0.

## 9. Limitations (honest)

- **Playwright E2E prepared, not executed.** Browser-level verification
  so far is manual (laptop screenshots). No E2E pass is claimed.
- **GitHub Actions CI prepared, not run.** The workflow file exists;
  the project has not been pushed to GitHub, so CI has never executed.
- **SQLite verified; PostgreSQL unverified on the laptop.** Docker
  Compose Postgres is ready, but every verified run used SQLite.
- **Performance evidence is a smoke bound** (50 drones / 50 missions,
  2000 ms), not load/stress/soak or concurrent-user testing.
- **No formal usability or accessibility audit** (e.g. Lighthouse/WAVE).
  Usability evidence is real manual use — which did find DEF-006 — but
  it is not a structured study.
- **Simulated only.** Flight behaviour, battery drain, and telemetry are
  simulated; there is no real drone, airspace, or telemetry integration,
  and the recommendation engine is rule-based scoring, not AI.
- **Coverage is statement coverage of the backend** (91%); frontend code
  is verified by build success and manual screen checks, not by an
  automated frontend test suite.
- **TC-101 run verdict not confirmed**; manual recorded-run evidence is
  therefore thinner than automated evidence, and is reported as such.

## 10. Conclusion and assessment readiness

DroneOps Pakistan was built under a working SQE process, not merely
tested at the end: planned quality gates per step, test design with
boundary/state-transition/negative techniques, execution evidence
captured before-and-after as work happened, a defect register containing
only real defects (three found by manual user testing, all six closed
with regression tests), and metrics whose definitions and bases are
stated exactly (77 passed / 91% coverage verified on the laptop
2026-12-23; pass rate 100% on its stated recorded basis; closure 6/6;
40/40 requirements traced; performance smoke timings inside a stated
bound). Prepared-but-unexecuted items — Playwright E2E, GitHub Actions
CI, PostgreSQL on the laptop — are declared as limitations rather than
dressed up as results. That combination of working software, traceable
evidence, and honest boundaries is the quality story Group 9 will
present in Week 16 (11–17 January 2027, CLO-2/CLO-3).

### Assessment readiness checklist

- [x] All nine modules + Scenario Lab implemented, database-driven,
  verified step by step on Nouman's laptop (Steps 0–10).
- [x] Automated suite: 77 passed, 91% coverage, verified on the laptop
  2026-12-23 (`TEST-REPORT.md`, `evidence/step10/`).
- [x] Test plan written (`TEST-PLAN.md`): objectives, scope, levels,
  entry/exit criteria, roles, tools, environment, schedule, test data,
  defect process, metric definitions, risks, deliverables.
- [x] RTM written (`RTM.md`): 40/40 requirements traced to real test
  function names or manual laptop evidence.
- [x] SQE lifecycle report written (this document).
- [x] Defect register complete: 6 real defects, root cause, fix,
  regression test, closure 6/6 (`DEFECT-REGISTER.md` + Quality Center).
- [x] Evidence pack filed: before/after screenshots and outputs,
  Steps 5–10, plus labelled code-refactoring pairs
  (`evidence/README.md`).
- [x] Quality Center live with real records: pass rate 100% (stated
  basis), closure 100%, manual/automated separation, TC-101 present.
- [x] Postman collection prepared (44 requests) for demo/API questions.
- [ ] Behaviour-preserving refactoring exercise: Nouman's own VS Code
  before/after screenshots with pytest before/after showing identical
  results (planned, §7.2).
- [ ] Record TC-101's manual run verdict in the Quality Center (only
  after actually performing it).
- [ ] Step 11 completion: user manual, deployment notes, demo rehearsal
  (including fallback if the map/CDN is unavailable — DEF-002 lesson).
- [ ] Optional if time allows, and only then claimed: execute Playwright
  E2E, push to GitHub so CI actually runs, verify PostgreSQL via Docker
  Compose on a team laptop, run a basic accessibility check.
- [ ] Viva preparation: each member able to explain their module, one
  defect they found or fixed, the metric definitions (pass rate with
  blocked excluded, closure rate, coverage), and why E2E/CI/Postgres
  are declared limitations rather than claimed results.
