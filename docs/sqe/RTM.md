# Requirement Traceability Matrix — DroneOps Pakistan

**Official project title:** Intelligent Drone Mission Planning and Execution
Management System for the Pakistani Context
**Team:** Group 9 — Abdul Hadi (frontend / UI-UX), Nouman Arshad
(backend / database / architecture), Hassan Irfan (simulation / testing / SQE)
**Assessment:** SQE, Week 16, 11–17 January 2027 (CLO-2 / CLO-3).

Every test name below is a real function in `backend/tests/` (verified by
grep against the test files), or the row cites dated manual laptop evidence
from `evidence/README.md`. Status meanings:

- **Verified (automated)** — covered by executed automated tests in the
  77-test suite (77 passed, 91% coverage, verified on Nouman's laptop
  2026-12-23).
- **Verified (manual+automated)** — automated tests plus manual laptop
  verification/screenshot evidence, used where the requirement is partly
  a UI or end-to-end behaviour that backend tests alone cannot prove.

The system is civilian and simulation-only; recommendation is rule-based
scoring, not AI. Playwright E2E is prepared but **not executed**, and the
GitHub Actions workflow is prepared but **has not run** — neither is used
as verification evidence for any row below.

| Requirement | Module | Test file(s) / test case names or manual evidence | Status |
|---|---|---|---|
| REQ-AUTH-01 — Login issues a JWT; authenticated identity retrievable (`/me`) | Auth / RBAC | `test_auth.py`: `test_admin_login_and_me`; `test_security.py`: `test_wrong_password_and_unknown_user_401` | Verified (automated) |
| REQ-AUTH-02 — RBAC enforced on the backend (admin / planner / operator permissions differ per operation) | Auth / RBAC | `test_auth.py`: `test_operator_cannot_manage_users`, `test_unauthenticated_rejected`; `test_security.py`: `test_operator_forbidden_writes`, `test_planner_cannot_manage_users`; `test_fleet.py`: `test_operator_can_view_but_not_create`; `test_quality_center.py`: `test_operator_reads_and_records_but_cannot_manage` | Verified (automated) |
| REQ-AUTH-03 — Admin user management: create users, duplicate email conflicts | Auth / RBAC | `test_auth.py`: `test_admin_creates_user_and_duplicate_email_conflicts`; `test_boundary.py`: `test_duplicate_drone_code_and_email` | Verified (automated) |
| REQ-AUTH-04 — Passwords hashed (PBKDF2), minimum-length validation, wrong password rejected | Auth / RBAC | `test_auth.py`: `test_short_password_validation`, `test_wrong_password_rejected`; hashing implemented in the auth service (PBKDF2, per `docs/DEVELOPMENT_CHECKLIST.md` Step 1); manual case TC-101 (wrong-password rejection) added by Nouman in the Quality Center — run verdict not confirmed, not claimed as passed | Verified (manual+automated) |
| REQ-FLEET-01 — Drone fleet CRUD with search/filter | Fleet | `test_fleet.py`: `test_admin_creates_and_lists_drone`, `test_update_battery_and_search_filter`; manual: Fleet screen on Nouman's laptop (`evidence/README.md` Step 5 before-state) | Verified (manual+automated) |
| REQ-FLEET-02 — Maintenance records for drones | Fleet | `test_fleet.py`: `test_maintenance_record_and_deactivate`; `test_analytics.py`: `test_low_battery_and_maintenance_alerts` | Verified (automated) |
| REQ-FLEET-03 — Deactivate (soft-delete) a drone; deactivated drones are not assignable/recommended | Fleet | `test_fleet.py`: `test_maintenance_record_and_deactivate`; manual: D-02 Hassan rejected as deactivated/inactive in the Step 5 recommendation result on Nouman's laptop, 2026-12-22 | Verified (manual+automated) |
| REQ-FLEET-04 — Bounds and uniqueness: battery/health 0–100 validated, duplicate drone code conflicts | Fleet | `test_fleet.py`: `test_duplicate_code_conflicts`, `test_battery_boundary_validation`; `test_boundary.py`: `test_battery_and_health_exact_edges`, `test_duplicate_drone_code_and_email` | Verified (automated) |
| REQ-MISS-01 — Mission CRUD including duplicate and cancel; operator read-only | Missions | `test_missions.py`: `test_create_and_lifecycle_happy_path`, `test_duplicate_cancel_and_operator_readonly`; manual: Missions screen incl. duplicated Lahore Flood Assessment on Nouman's laptop | Verified (manual+automated) |
| REQ-MISS-02 — Mission lifecycle transitions enforced; invalid and final-state transitions rejected | Missions | `test_missions.py`: `test_create_and_lifecycle_happy_path`, `test_invalid_transition_rejected`; `test_boundary.py`: `test_final_states_have_no_transitions` | Verified (automated) |
| REQ-MISS-03 — Only `available` drones can be assigned; overlapping bookings blocked (DEF-003 regression) | Missions | `test_missions.py`: `test_assign_requires_validation_and_available_drone`, `test_in_mission_drone_cannot_be_assigned`, `test_overlapping_assignment_blocked`; `test_boundary.py`: `test_overlapping_mission_booking_blocked` (incl. adjacent end = start allowed); manual: defect found by Nouman 2026-12-19, fix verified on his laptop | Verified (manual+automated) |
| REQ-MISS-04 — Fleet status syncs with mission lifecycle: running → `in_mission`, completed/failed → `available`; maintenance drone cannot start (DEF-004 regression) | Missions / Fleet | `test_missions.py`: `test_drone_status_syncs_with_mission_lifecycle`; `test_simulator.py`: `test_abort_marks_failed_and_frees_drone`; manual: Step 7 simulator flight on Nouman's laptop, D-01 battery 90% → 35%, status restored | Verified (manual+automated) |
| REQ-MISS-05 — Mission event/audit trail recorded (created and subsequent events) | Missions | `test_missions.py`: `test_schedule_validation_and_events` (asserts event trail starts with `created`); Quality Center changes are likewise audit-logged (Step 9) | Verified (automated) |
| REQ-MISS-06 — Schedule validation: end after start, reserve bounds, booking-window rules (window alone never auto-completes a mission) | Missions | `test_missions.py`: `test_schedule_validation_and_events`; `test_boundary.py`: `test_reserve_edges` (0/90 accepted, 91 rejected); design decision 2026-12-19: operator confirms Complete, auto-completion only from the simulator | Verified (manual+automated) |
| REQ-PLAN-01 — Waypoints: add (map click + manual), reorder, delete, validation; count 0/1/2 handled | Planner | `test_planner.py`: `test_waypoint_crud_reorder_and_validation`, `test_missing_waypoints_and_no_drone_reasons`; `test_boundary.py`: `test_planner_waypoint_count_0_1_2`; manual: map with 3 waypoints and route line verified on Nouman's laptop 2026-12-20 (DEF-005 fix) | Verified (manual+automated) |
| REQ-PLAN-02 — Route distance by haversine (known-distance check) | Planner | `test_planner.py`: `test_haversine_known_distance` | Verified (automated) |
| REQ-PLAN-03 — Feasibility: duration/battery estimation, GO/NO-GO with reasons; battery change flips feasibility; payload gate | Planner | `test_planner.py`: `test_feasible_plan_with_explanation`, `test_infeasible_plan_explains_battery`, `test_battery_change_changes_feasibility`; `test_boundary.py`: `test_payload_exactly_equal_vs_above`, `test_coordinate_extremes`; manual: GO 11.652 km / 15.54 min and 15.559 km / 54.59% battery on Nouman's laptop | Verified (manual+automated) |
| REQ-PLAN-04 — What-if calculation with a non-available drone shows an explicit warning; assignment stays blocked (DEF-006 regression) | Planner | `test_planner.py`: `test_in_mission_drone_calculates_with_warning`; manual: defect found by Nouman ("in mission drone kaise calculate kr skta?"), warning verified on his laptop 2026-12-22 | Verified (manual+automated) |
| REQ-REC-01 — Rule-based recommendation scoring: 55% battery margin, 20% battery health, 25% endurance headroom; best drone ranked first (not AI) | Recommendation | `test_recommendation.py`: `test_best_drone_ranked_and_maintenance_rejected`, `test_incomplete_route_recommends_nothing`; `test_integration_flow.py`: `test_full_journey_drone_to_analytics` (recommended drone assigned); manual: best D-01 Nouman, score 41.0/100, on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-REC-02 — Unsuitable drones rejected with reasons: in-mission, maintenance, payload, low battery, schedule conflict | Recommendation | `test_recommendation.py`: `test_in_mission_drone_never_recommended`, `test_payload_gate_rejects_small_drones`, `test_long_route_rejects_low_battery`, `test_schedule_conflict_rejected`, `test_best_drone_ranked_and_maintenance_rejected`; manual: D-02/D-03 rejected with reasons on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-SCEN-01 — Scenario Lab CRUD: dynamic scenarios, locations (lat/lng/priority/on-site duration), parameters; invalid coordinates and empty locations rejected | Scenario Lab | `test_scenario_lab.py`: `test_create_scenario_locations_and_parameters`, `test_invalid_coordinates_and_empty_locations`, `test_operator_read_only_and_update_delete`; `test_boundary.py`: `test_empty_scenario_analyze_rejected`; manual: Scenario Lab page and Lahore Flood Response on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-SCEN-02 — Priority-ordered analysis, no double assignment in one run, uncovered locations explained, rejection reasons | Scenario Lab | `test_scenario_lab.py`: `test_analyze_assigns_best_and_rejects_with_reasons`, `test_no_double_assignment_and_uncovered_explained` | Verified (automated) |
| REQ-SCEN-03 — Run history preserved across reruns; fleet/status change changes the rerun result | Scenario Lab | `test_scenario_lab.py`: `test_rerun_preserves_history_and_status_change_changes_result`; `test_integration_flow.py`: `test_scenario_reflects_fleet_change`; manual: run-history screen on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-SIM-01 — Simulator start guards: wrong status, no waypoints, and NO-GO plans cannot start | Simulator | `test_simulator.py`: `test_start_rejected_wrong_status_no_waypoints_and_no_go` | Verified (automated) |
| REQ-SIM-02 — Flight progress with pause/resume and battery telemetry | Simulator | `test_simulator.py`: `test_start_progress_pause_resume_complete`; manual: animated flight at 20x on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-SIM-03 — Completion/abort synchronise mission, drone status, and battery (auto-complete only when the simulated route finishes) | Simulator | `test_simulator.py`: `test_start_progress_pause_resume_complete`, `test_abort_marks_failed_and_frees_drone`; manual: auto-completion on Nouman's laptop, D-01 battery 90% → 35% matching the planner prediction | Verified (manual+automated) |
| REQ-SIM-04 — Simulator endpoints require authentication | Simulator | `test_simulator.py`: `test_simulator_requires_authentication`; `test_security.py`: `test_no_token_401_every_module` | Verified (automated) |
| REQ-ANLY-01 — Live dashboard KPIs and alerts computed from real records (counts match records exactly; low-battery/maintenance alerts) | Dashboard / Analytics | `test_analytics.py`: `test_dashboard_counts_match_records_exactly`, `test_low_battery_and_maintenance_alerts`, `test_analytics_math_and_breakdowns`; manual: live dashboard on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-ANLY-02 — Analytics filters (date/drone/category/status) narrow results correctly | Analytics | `test_analytics.py`: `test_filters_narrow_results`, `test_analytics_math_and_breakdowns`; manual: analytics screen (avg battery 54.59%) on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-ANLY-03 — PDF report generated from saved records (real PDF, filterable) | Analytics | `test_analytics.py`: `test_pdf_report_is_real_pdf` (content type and `%PDF` signature, incl. filtered report); manual: PDF downloaded on Nouman's laptop 2026-12-22 | Verified (manual+automated) |
| REQ-QA-01 — Test-case CRUD (module, requirement ref, steps, expected, priority, source); duplicate code rejected | Quality Center | `test_quality_center.py`: `test_manual_case_crud_and_pass_rate_math`, `test_unauthenticated_and_validation`; manual: Nouman added manual case TC-101 in the Quality Center | Verified (manual+automated) |
| REQ-QA-02 — Recorded runs (passed/failed/blocked); pass rate = passed/(passed+failed), blocked excluded; manual vs automated reported separately | Quality Center | `test_quality_center.py`: `test_manual_case_crud_and_pass_rate_math` (1 pass + 1 fail + 1 blocked recorded; blocked counted separately, manual pass rate 50%); manual: pass rate 100% (9 passed, 0 failed, 0 blocked) on Nouman's laptop 2026-12-22/23 | Verified (manual+automated) |
| REQ-QA-03 — Defect lifecycle (open/fixed/closed/reopened) and closure rate | Quality Center | `test_quality_center.py`: `test_defect_lifecycle_and_closure_rate`, `test_seed_is_real_and_idempotent` (closure 100%); manual: defects table DEF-001…DEF-006 all Closed on Nouman's laptop | Verified (manual+automated) |
| REQ-QA-04 — Quality metrics incl. requirement coverage (share of cases carrying a requirement ref), per-source split, defects by severity/status | Quality Center | `test_quality_center.py`: `test_seed_is_real_and_idempotent`, `test_manual_case_crud_and_pass_rate_math`; `test_integration_flow.py`: `test_full_journey_drone_to_analytics` (metrics endpoint sanity); manual: requirement coverage 100% of cases carry a ref, Step 9 laptop verification | Verified (manual+automated) |
| REQ-QA-05 — Seed is real and idempotent: 6 register defects + 9 recorded automated suite entries (2026-12-22 run, 51 passed), no duplication on re-seed, no invented per-test results | Quality Center | `test_quality_center.py`: `test_seed_is_real_and_idempotent` | Verified (automated) |
| REQ-SYS-01 — Fully database-driven: calculations, dashboard, analytics, and quality metrics come from stored records, no hard-coding | System | `test_analytics.py`: `test_dashboard_counts_match_records_exactly`; `test_integration_flow.py`: `test_full_journey_drone_to_analytics`, `test_scenario_reflects_fleet_change`; manual: seed drones D-001…D-004 appearing alongside manual D-01…D-03 on the laptop, all screens reflecting the same records | Verified (manual+automated) |
| REQ-SYS-02 — Security: 401 without/with garbage, tampered, or expired token on every module; SQL-injection strings never bypass login and are treated as text in search | System / Security | `test_security.py`: `test_no_token_401_every_module`, `test_garbage_and_tampered_token_401`, `test_expired_token_401`, `test_sql_injection_login_no_bypass`, `test_sql_injection_search_treated_as_text`; `test_analytics.py`: `test_analytics_requires_authentication`; `test_recommendation.py`: `test_recommendation_requires_auth_but_all_roles_can_read`; manual: security suite 8 passed on Nouman's laptop 2026-12-23 | Verified (manual+automated) |
| REQ-SYS-03 — Performance smoke: dashboard/analytics/lists/recommendation under 2000 ms with 50 drones + 50 missions | System | `test_performance_smoke.py`: `test_dashboard_and_analytics_with_50_drones_50_missions`, `test_recommendation_with_50_drones`; measured 2026-12-23: dashboard 75.8 ms, analytics 15.6 ms, drone list 12.7 ms, mission list 42.4 ms, recommendation 33.7 ms; manual: smoke suite 2 passed on Nouman's laptop | Verified (manual+automated) |
| REQ-SYS-04 — Cross-module integration journey works end to end (drone → mission → recommendation → simulator → analytics → quality) | System | `test_integration_flow.py`: `test_full_journey_drone_to_analytics`, `test_scenario_reflects_fleet_change`; manual: Steps 0–10 verified screen-by-screen on Nouman's laptop (`evidence/README.md`) | Verified (manual+automated) |
| REQ-SYS-05 — Health endpoint and interactive API docs available | System | `test_health.py`: `test_health`; manual: FastAPI docs at `localhost:8000/docs` screenshot on Nouman's laptop (Step 5 before-state, `evidence/README.md`) | Verified (manual+automated) |

## Coverage summary

- **40 / 40 requirements traced** to executed automated tests and/or
  dated manual laptop evidence (REQ-AUTH 4 + REQ-FLEET 4 + REQ-MISS 6 +
  REQ-PLAN 4 + REQ-REC 2 + REQ-SCEN 3 + REQ-SIM 4 + REQ-ANLY 3 +
  REQ-QA 5 + REQ-SYS 5 = 40).
- Automated basis: 77 tests in 14 files under `backend/tests/`
  (analytics 6, auth 6, boundary 9, fleet 6, health 1, integration 2,
  missions 8, performance smoke 2, planner 7, quality center 5,
  recommendation 7, scenario lab 6, security 8, simulator 4),
  **77 passed, 91% coverage, verified on Nouman's laptop 2026-12-23**.
- Manual basis: before/after screenshots and command outputs for
  Steps 5–10 in `evidence/README.md`; defect fixes for DEF-003/005/006
  verified on the laptop after Nouman found them in user testing.
- **Not used as evidence (prepared, not executed):** Playwright E2E
  (`tests/e2e/happy-path.spec.js`) and GitHub Actions CI
  (`.github/workflows/tests.yml`). Browser-level verification so far is
  manual. The Postman collection (44 requests) is prepared for
  manual/demo use.
- Honest caveats: TC-101 exists as a manual case but its run verdict is
  not confirmed, so it supports no pass claim; local verification uses
  SQLite (PostgreSQL via Docker Compose is ready but unverified on the
  laptop); performance evidence is a smoke bound, not load testing.
