import { test, expect } from "@playwright/test";

test("dev server serves the root page", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Quant Research|Next/);
});
