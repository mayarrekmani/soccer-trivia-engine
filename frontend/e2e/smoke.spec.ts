import { API } from "./env";
import { clean, expect, test } from "./helpers";

test("R400 R401 home shows the soccer name, footer and data date", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Soccer Trivia Engine");
  await expect(page.locator("footer")).toContainText("Not affiliated with FIFA, UEFA");
  await expect(page.locator("footer")).toContainText("Data updated");
  await expect(page.locator("body")).not.toContainText(/NFL/i);
  await expect(page.locator(".modes a")).toHaveCount(8);
});

test("R402 no accessibility violations, no sideways scroll", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("Data updated");
  await clean(page);
});

test("R470 data arriving late does not shift the page", async ({ page }) => {
  await page.setViewportSize({ width: 412, height: 823 });
  await page.addInitScript(() => {
    const w = window as unknown as { shifted: number };
    w.shifted = 0;
    new PerformanceObserver((l) => { for (const e of l.getEntries()) w.shifted += (e as unknown as { value: number }).value; })
      .observe({ type: "layout-shift", buffered: true });
  });
  await page.route(`${API}/**`, async (route) => { await new Promise((done) => setTimeout(done, 400)); await route.continue(); });
  for (const path of ["/", "/packs", "/ultimate", "/profile"]) {
    await page.goto(path, { waitUntil: "networkidle" });
    expect(await page.evaluate(() => (window as unknown as { shifted: number }).shifted), path).toBeLessThan(0.1);
  }
});

test("R470 the level link in the top strip reaches the progress card, also from another page", async ({ page }) => {
  await page.goto("/history");
  await page.getByRole("link", { name: /^Lv 1/ }).click();
  await expect(page.getByRole("region", { name: "Your progress details" })).toBeInViewport();
});
