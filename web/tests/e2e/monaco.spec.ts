import { test, expect } from "@playwright/test";

test("save a custom indicator via Monaco", async ({ page }) => {
  const name = `E2E_DBL_${Date.now()}`;
  await page.goto(`/indicators/${name}`);

  await expect(page.getByRole("heading", { name })).toBeVisible();

  // Monaco template is already valid; just hit Save.
  await page.getByRole("button", { name: /^save$/i }).click();

  // Toast appears with smoke test result
  await expect(page.locator(`text=Saved ${name}`)).toBeVisible({ timeout: 15_000 });

  // Redirected to /indicators
  await expect(page).toHaveURL(/\/indicators$/);
  await page.getByRole("tab", { name: /custom/i }).click();
  await expect(page.locator(`td:has-text("${name}")`)).toBeVisible();
});
