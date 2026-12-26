# Viva Q&A — DroneOps Pakistan

**Official title:** Intelligent Drone Mission Planning and Execution Management
System for the Pakistani Context
**Group 9:** Abdul Hadi (frontend / UI-UX) · Nouman Arshad (backend / database /
architecture) · Hassan Irfan (simulation / testing / SQE)
**SQE assessment:** 11–17 January 2027.

25 likely questions with short answers. Each is tagged with who should answer
first — anyone may add, but the tagged person leads. Answers state only what
was actually built and verified: civilian simulation-only, rule-based
recommendation (not AI), SQLite verified on Nouman's laptop, PostgreSQL/Docker
configured but not verified there, E2E/CI prepared not run, **77 tests / 91%
coverage** verified 2026-12-23, **6 defects closed** (3 found by Nouman).

---

**Q1. What is your architecture, and why a monolith with three tiers?**
*(Answer: Nouman)*
A three-tier monolith: React presentation tier, FastAPI application tier with
per-module services (fleet, missions, planner, recommendation, scenario,
simulator, analytics, quality), and a SQLAlchemy database tier. For a
three-person, ~4-week semester product, one deployable backend keeps
transactions and cross-module state (mission ↔ drone status) simple and
testable; microservices would add network failure modes we could not justify.
Module boundaries inside the monolith keep the code separable later if needed.

**Q2. Why FastAPI for the backend?**
*(Answer: Nouman)*
FastAPI gives typed request/response validation with Pydantic, automatic
OpenAPI docs at `/docs` (useful in this very demo), and fast TestClient-based
API testing, which is how most of our 77 tests run. Python also made the
planner/recommendation maths quick to write and unit-test. It is a pragmatic
fit, not a claim that other frameworks could not do it.

**Q3. Why React (with Vite and Tailwind) for the frontend?**
*(Answer: Abdul)*
The UI is state-heavy — map planner, live simulator, dashboards, filters — so
component-based React keeps each screen (Fleet, Missions, Planner, Scenario
Lab, Simulator, Analytics, Quality Center) self-contained and reusable. Vite
gives fast dev startup and a production build (`npm run build`), and Tailwind
kept styling consistent across nine modules without a large custom CSS burden.

**Q4. How is RBAC enforced — frontend or backend?**
*(Answer: Nouman)*
In the backend. Every protected endpoint checks the JWT's role
(Administrator / Mission Planner / Drone Operator) before executing; the
frontend only hides what a role cannot use, which is convenience, not security.
Our security tests prove it: no token returns 401 on every module, and
operator/planner tokens attempting restricted actions are denied even when the
request is sent directly to the API.

**Q5. How does JWT authentication work here?**
*(Answer: Nouman)*
On login the backend verifies credentials and issues a signed HS256 JWT
containing the user's identity and role, expiring after
`ACCESS_TOKEN_EXPIRE_MINUTES` (480 by default). The frontend sends it as a
Bearer token; the backend verifies signature and expiry on each request, so no
server-side session table is needed. Tampered and expired tokens are rejected —
both cases are in `test_security.py`.

**Q6. How are passwords stored?**
*(Answer: Nouman)*
Never in plain text. Passwords are hashed with PBKDF2-HMAC-SHA256 using a
per-password random salt and 260,000 iterations (Python standard library), and
verification recomputes and compares the digest. The seeded demo accounts
(admin/planner/operator) exist only for local demonstration and would be
removed/changed in any real deployment.

**Q7. Explain the mission state machine.**
*(Answer: Nouman)*
A mission moves in one enforced order: Created → Validated → Assigned →
Scheduled → In Progress (Start) → Completed or Failed, and invalid jumps are
rejected by the backend. The scheduled window is only a booking window — the
operator confirms Complete; nothing auto-completes from the clock alone, while
in the simulator completion happens when the simulated route finishes.
Boundary tests cover transitions attempted from final states.

**Q8. What was DEF-003 and what rule fixed it?**
*(Answer: Nouman — he found it)*
During Step 3 user testing, Nouman found in-mission drone D-03 Hadi could be
assigned to a second mission, because assignment checked maintenance/overlap
but not current status. The fix is an allowlist: only drones with status
`available` can be assigned; every other status is rejected with a reason, and
a regression test now covers "assign a busy drone". Lesson: user/acceptance
testing found what our unit tests had not thought to cover.

**Q9. What was DEF-004 — the status-sync defect?**
*(Answer: Hassan)*
Mission transitions did not update the drone record, so after a mission
completed its drone still showed "In Mission" in Fleet. Now Start sets the
drone to `in_mission`, Complete/Failed returns it to `available`, a
maintenance drone cannot start a mission, and assign/schedule alone leave it
`available` because it is booked, not flying. A cross-module regression test
guards the sync.

**Q10. What was DEF-005 and what process lesson did it teach?**
*(Answer: Abdul)*
The Mission Planner menu always showed the placeholder because `PlannerPage`
was imported in `App.jsx` but its route was never wired — the file existed in
every zip, yet the screen never rendered. Nouman's screen report was correct
from the start, and the fix was verified by his screenshot showing the map,
3 waypoints and a GO result. Lesson: verify the shipped artifact end to end
(navigation → route → rendered screen); file presence is not proof.

**Q11. How do you calculate route distance — why haversine?**
*(Answer: Hassan)*
Each leg between consecutive waypoints uses the haversine formula on
latitude/longitude, which gives great-circle distance on a sphere and stays
accurate at city scale, unlike treating degrees as flat Cartesian units. Leg
distances are summed for total route distance — e.g. our verified Lahore
3-waypoint route measured 15.559 km. It is an approximation (Earth is not a
perfect sphere), which is acceptable for feasibility planning.

**Q12. State the battery feasibility formula, including reserve.**
*(Answer: Hassan)*
`duration = distance / speed`; `effective endurance = max_flight_minutes ×
battery_health%`; `consumption% = duration / effective endurance × 100`. A
route is feasible only if it has at least 2 waypoints, consumption ≤ current
battery − reserve, and duration ≤ effective endurance — the reserve is a
safety margin that must remain untouched. On the reference route: 15.559 km
needed 54.59% battery, leaving 35.41%.

**Q13. How does recommendation scoring work — is it AI?**
*(Answer: Nouman)*
No — it is transparent rule-based scoring, and we do not claim AI. Ineligible
drones (not available, insufficient payload, infeasible route) are rejected
first with explicit reasons; eligible drones are scored out of 100 with
weights **55% battery margin, 20% battery health, 25% endurance headroom**.
Battery margin dominates because returning safely matters most, and every
score can be explained to an operator — which a black-box model could not.

**Q14. How does Scenario Lab avoid double-assigning a drone, and how is priority handled?**
*(Answer: Hassan)*
Incidents are processed in priority order, and once a drone is allocated to an
incident it is removed from the pool for the remaining incidents in that run,
so no drone is ever promised twice. Each candidate pairing must still pass
the same feasibility rules (availability, payload, battery with reserve), and
unassigned incidents are reported with reasons rather than silently dropped.
Our Lahore Flood Response scenario (Airport / Johar Town / Ali Park) has
3 recorded runs demonstrating this.

**Q15. How do you know the simulator agrees with the planner?**
*(Answer: Hassan)*
Both use the same battery model: the planner predicts consumption from
distance/speed/endurance, and the simulator drains battery by the same
formula as simulated time advances along the route. On the reference route
the planner predicted 35.41% remaining and the simulator finished at 35.4% —
matching to rounding. Simulator tests assert this consistency, and on
completion the mission completes and the drone returns to `available`.

**Q16. Define your analytics metrics — utilization and completion.**
*(Answer: Abdul)*
Completion rate is completed missions divided by missions that reached an
outcome, computed live from mission records under the selected filters.
Fleet utilization reflects how much of the fleet is actively engaged versus
available/inactive, again derived from current drone and mission records —
nothing is typed in. Because analytics read the same database as every other
module, completing a mission in the demo visibly moves the numbers.

**Q17. How is the PDF report generated?**
*(Answer: Abdul)*
The backend builds the report from the same analytics queries the dashboard
uses, applying the user's selected filters, and returns it as a downloadable
PDF file. Generating it server-side guarantees the PDF matches the database at
request time rather than being a stale export. We also keep a pre-downloaded
copy in the demo only as a backup if the live download is slow.

**Q18. Manual vs automated testing — and what does "Blocked" mean?**
*(Answer: Hassan)*
Automated tests (77 pytest cases: unit/service, API/integration, boundary,
security, performance smoke) run repeatably and guard regressions; manual
tests (e.g. TC-101, plus Nouman's laptop verification of Steps 0–9 with
screenshots) judge real screens and usability, which automation here does not.
A manual case marked **Blocked** could not be executed (e.g. a prerequisite
failed), so it is neither pass nor fail — and a manual verdict is only
recorded when a human actually ran and judged it, never auto-recorded.

**Q19. What are the pass-rate and defect-closure formulas?**
*(Answer: Hassan)*
Pass rate = `passed / (passed + failed)`; Blocked cases are excluded from the
denominator because they were not executed, so they neither inflate nor deflate
the rate. Defect closure = `closed / total defects` = 6/6 = 100%. Both are
computed in the Quality Center from stored test/defect records, and the
current pass rate is 100%.

**Q20. Coverage is 91% — what does that actually prove, and not prove?**
*(Answer: Hassan)*
It proves 91% of backend statements (2,167 total) were executed by the test
suite, with per-service coverage from 84% (missions, planner) to 100% (auth).
It does **not** prove correctness: a covered line can still assert the wrong
thing, which is exactly why DEF-003/005/006 were found by manual testing
despite passing suites. We treat coverage as a map of untested code, not a
quality certificate.

**Q21. Give examples of your boundary and security testing.**
*(Answer: Hassan)*
Boundary (`test_boundary.py`): battery/health at 0, 100, −1, 101; latitude/
longitude at ±90/±180; reserve 0/90/91; waypoint counts 0/1/2; payload exactly
equal vs just above capacity; back-to-back (adjacent) mission overlap; and
transitions from final states. Security (`test_security.py`): no-token 401 on
every module, garbage/tampered/expired tokens, operator/planner RBAC denials,
wrong password, and SQL-injection strings in login and search. Both suites
were executed 2026-12-23 as part of the 77-test run.

**Q22. What is refactoring, and how did you prove behaviour was preserved?**
*(Answer: Nouman)*
Refactoring is restructuring code without changing its external behaviour —
for example replacing the incomplete assignment check with an explicit
`available`-only allowlist (DEF-003) or wiring the missing planner route
(DEF-005). Proof is empirical: run pytest **before** the change and **after**,
with the same suite passing, plus a new regression test for the defect itself.
Our evidence pack shows before/after code pairs for DEF-003–DEF-006, with
reconstructed "before" snippets honestly labelled as reconstructed, not
passed off as old screenshots.

**Q23. SQLite vs PostgreSQL — which did you actually verify?**
*(Answer: Nouman)*
SQLite is the verified path: the full system and 77-test suite were run on
Nouman's laptop against SQLite via SQLAlchemy. PostgreSQL is configured
(`docker-compose.yml`, `DATABASE_URL`) because it is the right production
choice for concurrent multi-user access, but it has **not** been verified on
the team laptop and we do not claim otherwise. SQLAlchemy keeps the switch a
configuration change rather than a rewrite.

**Q24. What are the system's limitations?**
*(Answer: Hassan)*
It is simulation-only: no real drone, telemetry, weather, or airspace
integration, and flight behaviour follows our simplified battery/speed model.
Playwright E2E tests and the GitHub Actions CI workflow are prepared but not
yet run; performance evidence is a smoke bound (dashboard 75.8 ms with
50 drones/50 missions), not load testing; and no formal usability/accessibility
audit has been done. Migrations are also minimal — `create_all` plus additive
columns, no Alembic yet.

**Q25. What is your future work?**
*(Answer: Abdul)*
In order: run the prepared Playwright E2E suite and CI pipeline; verify the
PostgreSQL/Docker path and add Alembic migrations; add weather/wind effects
and no-fly-zone checks to feasibility; and only then consider real telemetry
integration with proper regulatory approval. A learned recommendation model
could be explored later, but only if it stays explainable — the current
rule-based scoring is a deliberate, defensible choice for a safety-adjacent
decision.
