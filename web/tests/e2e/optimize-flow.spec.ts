import { test, expect } from "@playwright/test";

test("optimize → live progress → heatmap → drill-in", async ({ page }) => {
  // Seed: save a strategy via the API
  const id = `e2e-opt-${Date.now()}`;
  const setupRes = await page.request.put(`/api/strategies/${id}`, {
    data: {
      name: "E2E opt",
      universe: "SET100",
      parameters: [{ name: "fast", type: "int", default: 5, range: [5, 7, 1] }],
      entry_rules: {
        op: "AND",
        conditions: [
          {
            lhs: { fn: "SMA", args: ["close", "$fast"] },
            op: ">",
            rhs: "close",
          },
        ],
      },
      exit_rules: { op: "OR", conditions: [{ type: "stop_loss", pct: -5 }] },
      execution: {
        commission_pct: 0.15,
        slippage_bps: 5,
        fill: "next_open",
        sizing: { type: "pct_equity", value: 10 },
      },
    },
  });
  expect(setupRes.ok()).toBeTruthy();

  await page.goto("/optimize/new");

  await page.getByRole("combobox").first().click();
  await page.getByRole("option", { name: /E2E opt/i }).click();

  // Submit with the default axis derived from the parameter range
  await page.getByRole("button", { name: /submit optimization/i }).click();

  // Live job page
  await expect(page.locator("text=Live optimization")).toBeVisible({ timeout: 10_000 });

  // Wait until auto-redirected to /runs/<id>
  await page.waitForURL(/\/runs\//, { timeout: 120_000 });

  // Heatmap shows up
  await expect(page.locator("svg[role='img']")).toBeVisible({ timeout: 30_000 });

  // Drill-in: click a cell
  await page.locator("svg[role='img'] rect").first().click();
  await expect(page.locator("text=Combo #")).toBeVisible();
});
