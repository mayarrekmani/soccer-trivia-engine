import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { expect, test as base, type Page } from "@playwright/test";
import { PY, backendDir, e2eDatabaseUrl } from "./env";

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
  await page.evaluate(() => Promise.all(document.getAnimations().filter((a) => a.effect?.getTiming().iterations !== Infinity).map((a) => a.finished.catch(() => {}))));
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

const TARGET = "import sys; from sqlalchemy import create_engine, text; sys.stdout.reconfigure(encoding='utf-8'); print(create_engine(sys.argv[1]).connect().execute(text(\"select p.display_name from questions q join players p on p.player_id = (q.payload->>'target_player_id')::int where q.id = :i\"), {'i': sys.argv[2]}).scalar())";

/** Starts a typed photo round and reads the right name from the e2e database, never from the API. */
export async function startWho(page: Page): Promise<string> {
  const made = page.waitForResponse((r) => r.url().endsWith("/game/generate"));
  await start(page, "/who");
  const { challenge_id } = await (await made).json();
  return execFileSync(PY, ["-c", TARGET, e2eDatabaseUrl(), challenge_id], { cwd: backendDir, encoding: "utf8" }).trim();
}

export async function answer(page: Page, name: string) {
  await page.getByRole("combobox", { name: "Your answer" }).fill(name);
  await page.getByRole("button", { name: "Submit" }).click();
}

export async function start(page: Page, path: string, level: "Easy" | "Medium" | "Hard" = "Medium") {
  // the remembered level arrives from the server and would overwrite an earlier choice
  await page.goto(path, { waitUntil: "networkidle" });
  await page.getByLabel(level).check();
  await page.getByRole("button", { name: "Start round" }).click();
}
