import { test, expect } from "@playwright/test";

test("create strategy, save, then run backtest", async ({ page }) => {
  await page.goto("/strategies");
  await page.getByRole("link", { name: /new strategy/i }).click();

  await expect(page.getByRole("heading", { name: /edit strategy/i })).toBeVisible();

  // Fill name
  const nameInput = page.locator('input[type="text"]').first();
  await nameInput.fill("E2E demo");

  // Add a parameter
  await page.getByRole("button", { name: /add parameter/i }).click();

  // Add an entry condition (default: close > 0)
  await page.locator('button:has-text("Add condition")').first().click();

  // Save
  await page.getByRole("button", { name: /^save$/i }).click();
  await expect(page.locator("text=Saved").first()).toBeVisible({ timeout: 5_000 });

  // Run backtest from the inline panel
  await page.getByRole("button", { name: /run backtest/i }).click();

  // KPI cards appear
  await expect(page.locator("text=Sharpe")).toBeVisible({ timeout: 60_000 });
});
