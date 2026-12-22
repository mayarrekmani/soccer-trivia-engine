import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

const axe = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");

test("R400 R401 home shows the soccer name, footer and data date", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Soccer Trivia Engine");
  await expect(page.locator("footer")).toContainText("Not affiliated with FIFA, UEFA");
  await expect(page.locator("footer")).toContainText("Data updated");
  await expect(page.locator("body")).not.toContainText(/NFL/i);
});

test("R402 no accessibility violations, no sideways scroll", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("Data updated");
  await page.addScriptTag({ content: axe });
  const found = await page.evaluate(async () => (await (window as unknown as { axe: { run(): Promise<{ violations: { id: string }[] }> } }).axe.run()).violations.map((v) => v.id));
  expect(found).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
