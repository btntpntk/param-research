import { test, expect } from "@playwright/test";

const ROUTES = ["/", "/strategies", "/indicators", "/runs", "/settings"];
const WIDTHS = [320, 768, 1440];

for (const route of ROUTES) {
  for (const width of WIDTHS) {
    test(`snapshot ${route} @ ${width}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(route);
      await page.waitForLoadState("networkidle");
      await expect(page).toHaveScreenshot(`${route.replace(/\//g, "_") || "_"}-${width}.png`, {
        maxDiffPixelRatio: 0.02,
        fullPage: true,
      });
    });
  }
}
