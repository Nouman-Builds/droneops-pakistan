# Defect Register — DroneOps Pakistan (SQE Evidence)

Group 9: Abdul Hadi, Nouman Arshad, Hassan Irfan.
Rule: only real defects actually found during development are listed. A defect is
"Verified" only after Nouman confirmed the fix on his own laptop; otherwise it
stays "Fixed — awaiting laptop verification".

## Summary

| ID | Defect | Found by | Severity | Status |
|----|--------|----------|----------|--------|
| DEF-001 | Flood template route needed 137% battery | Unit test (prototype) | Major | Fixed |
| DEF-002 | No-map fallback froze dashboard when Leaflet CDN failed | Muse review after Nouman's report | Major | Fixed |
| DEF-003 | In-mission drone (D-03 Hadi) could be assigned to another mission | Nouman, user testing Step 3 | Critical | Fixed + Verified |
| DEF-004 | Drone Fleet status never synced with mission Start/Complete | Muse follow-up review | Major | Fixed |
| DEF-005 | Mission Planner placeholder always rendered — PlannerPage imported but route never wired | Nouman, user testing Step 4 | Critical | Fixed + Verified |
| DEF-006 | In-mission drone could Calculate in Planner with no warning | Nouman, user testing Step 4 | Minor (usability) | Fixed + Verified (Step 5 zip, laptop 2026-12-22) |

## Details

### DEF-001 — Route needing 137% battery
- **Where:** Early prototype mission templates.
- **What happened:** A flood-assessment template route required more battery than
  a full charge, so it could never be flown as planned.
- **Root cause:** Template data was never checked against the battery model.
- **Fix:** Template corrected; battery feasibility is now calculated, not assumed.
- **Lesson for viva:** Unit tests catch data defects, not only code defects.

### DEF-002 — Dashboard freeze when map library failed to load
- **Where:** Early prototype dashboard.
- **What happened:** If the Leaflet CDN failed, the no-map fallback was missing a
  method, so switching templates could freeze the dashboard.
- **Root cause:** Fallback path was written but never exercised.
- **Fix:** Fallback completed and tested with the map library unavailable.
- **Lesson for viva:** Error/fallback paths need their own tests.

### DEF-003 — In-mission drone assignable (found by Nouman)
- **Where:** Step 3 Mission Management, drone assignment.
- **What happened:** D-03 Hadi was already In Mission, yet the system allowed
  assigning it to another mission.
- **Root cause:** Assignment checked maintenance/overlap but not current status.
- **Fix:** Only drones with status `available` can be assigned; others are
  rejected with a reason. Regression test added (suite: 20 passed).
- **Verified:** Nouman confirmed on his laptop, 2026-12-19.
- **Lesson for viva:** User/acceptance testing found what unit tests missed —
  the test cases had not covered "assign a busy drone".

### DEF-004 — Fleet status not synced with mission lifecycle
- **Where:** Step 3, Fleet Management vs Mission lifecycle.
- **What happened:** After a mission Completed, its drone still showed
  "In Mission" in Fleet.
- **Root cause:** Mission transitions did not update the drone record.
- **Fix:** Start → drone `in_mission`; Complete/Failed → drone back to
  `available`; a maintenance drone cannot start a mission. Regression test added.
- **Lesson for viva:** Cross-module state consistency needs explicit tests.

### DEF-005 — Planner page never rendered (found by Nouman)
- **Where:** Step 4 Map Planner, frontend routing (`App.jsx`).
- **What happened:** The Mission Planner menu always showed the placeholder,
  on every zip and server version Nouman tried.
- **Root cause:** `PlannerPage` was imported but its route was never wired, so
  the placeholder branch always rendered. File presence in the zip was mistaken
  for proof the screen worked.
- **Fix:** Route wired in `droneops-pakistan-step4-fixed.zip`.
- **Verified:** Nouman's screenshot, early 2026-12-20 — map, 3 waypoints, route
  line, GO feasible 11.652 km / 15.54 min.
- **Lesson for viva:** Verify the shipped artifact end to end (navigation →
  route → rendered screen), and believe the tester's screen report first.

### DEF-006 — What-if calculation with a busy drone, no warning (found by Nouman)
- **Where:** Step 4 Mission Planner, Calculate.
- **What happened:** In-mission D-03 could run Calculate and get a GO result
  with no indication the drone was unavailable. Nouman asked: "in mission drone
  kaise calculate kr skta?"
- **Root cause:** Planner calculation is a what-if feasibility check (assignment
  itself stays blocked for non-available drones), but the UI never said so.
- **Fix:** Amber what-if warning when calculating with a non-available drone;
  planner regression tests pass (7 passed). Included in the Step 5 zip.
- **Status:** Fixed + Verified on Nouman's laptop with Step 5, 2026-12-22.
- **Lesson for viva:** A correct calculation can still be a usability defect if
  the system does not explain what the result means.

## Testing snapshot (actual executions only)

- Final backend suite: 77 tests, all passing, 91% coverage, verified on
  Nouman's laptop 2026-12-23 (Step 10). Growth: 27 (Step 4) → 35 → 41 →
  45 → 51 → 56 → 77 (Step 10); coverage held ~90–91%.
- Steps 0–10 verified on Nouman's laptop; all 6 defects closed.
