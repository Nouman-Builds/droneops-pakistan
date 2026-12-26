# Playwright E2E tests — DroneOps Pakistan

**Status: prepared 2026-12-23 (Step 10), NOT yet executed.** These tests
exist so the browser-level journey can be automated; no pass is claimed
until they have actually been run. The same journey is already covered
at API level by `backend/tests/test_integration_flow.py` (executed).

## What is covered

`happy-path.spec.js`:

1. Login as planner → Command Dashboard + "API connected"
2. Fleet Management shows seeded drone D-001 from the database
3. Mission Planner → "Recommend Best Drone" → recommendation result
4. Wrong password stays on the login screen

## How to run (when ready)

Prerequisites: backend on `http://localhost:8000` (seeded) and frontend
on `http://localhost:5173`, both running.

```powershell
cd droneops-pakistan\tests\e2e
npm init -y
npm install -D @playwright/test
npx playwright install chromium
npx playwright test happy-path.spec.js
```

Optional: `E2E_BASE_URL` environment variable overrides the frontend
URL. After a real run, record the date and result in
`docs/sqe/TEST-REPORT.md` and the evidence pack — only then may it be
reported as executed.
