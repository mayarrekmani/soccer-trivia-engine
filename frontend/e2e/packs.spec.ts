import type { Page, Route } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { PY, backendDir, e2eDatabaseUrl } from "./env";
import { clean, expect, test } from "./helpers";

const TARGET = "import sys; from sqlalchemy import create_engine, text; print(create_engine(sys.argv[1]).connect().execute(text(\"select payload->>'target_player_id' from questions where id = :i\"), {'i': sys.argv[2]}).scalar())";

// Signed in, so every call goes through the website's own API proxy, as on the live site.
async function signUp(page: Page, name: string): Promise<Record<string, string>> {
  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill("a long test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  const csrf = await page.evaluate(() => JSON.parse(localStorage.getItem("soccer-trivia-account")!).csrf as string);
  return { "x-requested-with": "soccer-trivia", "x-csrf-token": csrf, origin: new URL(page.url()).origin };
}

/** Wins Hard photo rounds until the account holds `coins`; the server does the paying. */
async function earn(page: Page, headers: Record<string, string>, coins: number) {
  const post = async (path: string, data: object) => (await page.request.post(`/api${path}`, { headers, data })).json();
  for (let have = 0, rounds = 0; have < coins; rounds++) {
    expect(rounds).toBeLessThan(30);
    const ch = await post("/game/generate", { mode: "player_identification", difficulty: "hard" });
    await page.waitForTimeout(1100); // faster answers are not paid
    const player_id = execFileSync(PY, ["-c", TARGET, e2eDatabaseUrl(), ch.challenge_id], { cwd: backendDir, encoding: "utf8" }).trim();
    await post("/game/validate", { challenge_id: ch.challenge_id, player_id });
    have = (await post("/progress/claim", { challenge_id: ch.challenge_id })).coins_total;
  }
}

const balance = async (page: Page) => Number(/Coins: (\d+)/.exec(await page.getByRole("status").filter({ hasText: "Coins:" }).innerText())![1]);

test("R451 R452 a double-clicked buy through the site proxy charges once and the cards are kept", async ({ page }, info) => {
  test.setTimeout(120_000);
  const headers = await signUp(page, `packs_${info.project.name}_${info.retry}`);
  await earn(page, headers, 100);
  await page.goto("/packs");
  await expect(page.getByText(/a day; \d+ left today/)).toBeVisible();
  const before = await balance(page);
  const sent = page.waitForRequest("**/packs/standard/buy");
  await page.getByRole("button", { name: "Buy for 100 coins" }).dblclick();
  const request = await sent;
  expect(new URL(request.url()).pathname).toBe("/api/packs/standard/buy");
  expect(new URL(request.url()).origin).toBe(new URL(page.url()).origin);
  expect(request.headers()["idempotency-key"]).toBeTruthy();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  await page.getByRole("button", { name: "Skip" }).click();
  const ids = await page.locator(".pack-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-card")!));
  expect(ids).toHaveLength(3);
  expect(ids.every(Boolean)).toBe(true);
  await expect.poll(() => balance(page)).toBe(before - 100);
  await clean(page);

  await page.reload(); // a reload buys nothing
  await expect(page.getByRole("heading", { name: "Your pack" })).toHaveCount(0);
  await expect.poll(() => balance(page)).toBe(before - 100);
  const poor = await page.request.post("/api/packs/legend/buy", { headers: { ...headers, "idempotency-key": "too-poor-to-buy-1" }, data: {} });
  expect(poor.status()).toBe(402);

  await page.goto("/collection");
  await expect(page.getByRole("heading", { name: new RegExp(`^Album: ${new Set(ids).size} of`) })).toBeVisible();
});

const PACK = { pack: "standard", title: "Standard", price: 100, size: 3, guarantee: "The first card is Uncommon or better", series: "All series",
  rarities: ["Common", "Uncommon", "Rare", "Elite", "Iconic"], odds: [60, 28, 9, 2.5, 0.5], first_card_odds: [0, 70, 22.5, 6.25, 1.25] };
const SHOP = { coins: 500, cap: 1500, left: 1500, waiting: [], packs: [PACK] };
/** Answers API calls only; the page itself is also at /packs. */
const api = (json: unknown) => (r: Route) => (r.request().resourceType() === "fetch" ? r.fulfill({ json }) : r.fallback());
const CARDS = [1, 2, 3].map((i) => ({ card_id: `c${i}`, player_id: `${i}`, display_name: `Test Player ${i}`, position: "ST", team: null, series: "Base", season_year: 2023, rating: 80 + i, rarity: "Rare", colors: ["#034694", "#FFFFFF"] }));

test("R452 the pack page shows price, guarantee and odds first, and the reveal can be skipped", async ({ page }) => {
  let bought = 0;
  await page.route("**/packs", api(SHOP));
  await page.route("**/packs/standard/buy", (r) => { bought++; return api({ coins: 400, replay: false, cards: CARDS })(r); });
  await page.goto("/packs");
  await expect(page.getByText("The first card is Uncommon or better")).toBeVisible();
  await expect(page.getByRole("cell", { name: "28%" })).toBeVisible();
  await clean(page);
  await page.getByRole("button", { name: "Buy for 100 coins" }).click();
  await expect(page.getByText("Face down")).toHaveCount(3);
  await page.getByRole("button", { name: "Turn over next card" }).click();
  await expect(page.getByText("Test Player 1")).toBeVisible();
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.getByText("Test Player 3")).toBeVisible();
  expect(bought).toBe(1);
});

test("R452 a retry after a server error reuses the key, and too few coins cannot buy", async ({ page }) => {
  const keys: string[] = [];
  await page.route("**/packs", api(SHOP));
  await page.route("**/packs/standard/buy", (r) => {
    keys.push(r.request().headers()["idempotency-key"]);
    return keys.length === 1 ? r.fulfill({ status: 500, json: { detail: "boom" } }) : r.fulfill({ json: { coins: 400, replay: true, cards: CARDS } });
  });
  await page.goto("/packs");
  const buy = page.getByRole("button", { name: "Buy for 100 coins" });
  await buy.click();
  await expect(page.getByRole("alert").filter({ hasText: "The game server had a problem" })).toBeVisible();
  await buy.click();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  expect(keys[1]).toBe(keys[0]);
  await page.route("**/packs", api({ ...SHOP, coins: 40 }));
  await page.reload();
  await expect(page.getByRole("button", { name: "Need 60 more coins" })).toBeDisabled();
});
