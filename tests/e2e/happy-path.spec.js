// DroneOps Pakistan — Playwright E2E happy path (Step 10).
// STATUS: prepared 2026-12-23, NOT yet executed. See README.md in this
// folder for how to run it. Do not report it as passed until it has
// actually been run against a live backend + frontend.
const { test, expect } = require('@playwright/test');

const BASE = process.env.E2E_BASE_URL || 'http://localhost:5173';

test('login -> fleet -> planner -> recommendation', async ({ page }) => {
  await page.goto(BASE);

  // Login as planner (seeded demo account).
  await page.locator('input[type="email"]').fill('planner@droneops.pk');
  await page.locator('input[type="password"]').fill('Planner@123');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Command Dashboard')).toBeVisible();
  await expect(page.getByText('API connected')).toBeVisible();

  // Fleet shows seeded drones from the database.
  await page.getByRole('button', { name: 'Fleet Management' }).click();
  await expect(page.getByText('D-001')).toBeVisible();

  // Planner: pick a mission with waypoints, ask for a recommendation.
  await page.getByRole('button', { name: 'Mission Planner' }).click();
  await expect(page.getByText('Best Drone Recommendation')).toBeVisible();
  await page.getByRole('button', { name: 'Recommend Best Drone' }).click();
  await expect(page.getByText(/Best drone|eligible/i)).toBeVisible();
});

test('wrong password is rejected', async ({ page }) => {
  await page.goto(BASE);
  await page.locator('input[type="email"]').fill('admin@droneops.pk');
  await page.locator('input[type="password"]').fill('Wrong@123');
  await page.getByRole('button', { name: 'Sign in' }).click();
  // Still on the login screen: dashboard never appears.
  await expect(page.getByRole('button', { name: 'Sign in' })).toBeVisible();
});
