import { readFileSync } from "node:fs";
import { expect, test as base, type Page } from "@playwright/test";

const axe = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const image = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="#7a8a80"/><circle cx="20" cy="18" r="9" fill="#d5ddd7"/></svg>';

/** The fixture's photos do not exist: every photo is answered here, so nothing ever reaches Wikimedia. */
export const test = base.extend<{ noPhotos: void }>({
  noPhotos: [async ({ context }, use) => {
    await context.route(/\/photo\/|wikimedia\.org/, (route) => route.fulfill({ contentType: "image/svg+xml", body: image }));
    await use();
  }, { auto: true }],
});
export { expect };

export async function clean(page: Page) {
  await page.addScriptTag({ content: axe });
  const found = await page.evaluate(async () => (await (window as unknown as { axe: { run(): Promise<{ violations: { id: string }[] }> } }).axe.run()).violations.map((v) => v.id));
  expect(found).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

/** Every API response body from here on, to show what was sent before the reveal. */
export function record(page: Page, api: string) {
  const bodies: Promise<string>[] = [];
  page.on("response", (r) => { if (r.url().startsWith(api) && !r.url().includes("/photo/")) bodies.push(r.text().catch(() => "")); });
  return async () => (await Promise.all(bodies)).join("\n");
}

export async function start(page: Page, path: string, level: "Easy" | "Medium" | "Hard" = "Medium") {
  await page.goto(path);
  await page.getByLabel(level).check();
  await page.getByRole("button", { name: "Start round" }).click();
}
