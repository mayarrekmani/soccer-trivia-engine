import type { Route } from "@playwright/test";
import { clean, expect, test } from "./helpers";

test("R453 every card opens with its own rating, attributes and formula", async ({ page }) => {
  await page.goto("/ultimate");
  await expect(page.getByRole("heading", { name: /^Ultimate Team: \d+ cards$/ })).toBeVisible();
  await page.locator("button.utile").first().click();
  const card = page.getByRole("dialog");
  await expect(card.locator(".ucard-rating b")).toHaveText(/^\d+$/);
  await expect(card.locator(".ucard-rarity")).toContainText(/Common|Uncommon|Rare|Elite|Iconic/);
  await expect(card).toContainText("Custom rating");
  await expect(card).toContainText("Photo: Fixture Author");
  await clean(page);
  await card.getByRole("button", { name: "Close" }).click();
  await expect(card).toHaveCount(0);
});

test("R455 duplicates become training points and an upgrade is bought with them", async ({ page }) => {
  const book = { unique: 1, copies: 3, training: 100, coins: 500, cap: 1500, left: 1500, costs: { points: [40, 80, 160], coins: [50, 100, 200], per_duplicate: { Rare: 40 } },
    cards: [{ card_id: "c1", player_id: "1", display_name: "Test Player", position: "ST", team: null, series: "Base", season_year: 2023, rating: 88, rarity: "Rare", quantity: 3, level: 0, shown: 88, used: 1 }] };
  const sent: unknown[] = [];
  const api = (json: unknown) => (r: Route) => { if (r.request().method() === "POST") sent.push(r.request().postDataJSON()); return r.fulfill({ json }); };
  await page.route("**/ultimate/collection", (r) => r.fulfill({ json: book }));
  await page.route("**/ultimate/cards/c1/convert", api({ gained: 80, training: 180 }));
  await page.route("**/ultimate/cards/c1/upgrade", api({ level: 1 }));
  await page.goto("/cards");
  await page.getByText("Test Player").click();
  await clean(page);
  await page.getByRole("button", { name: "Turn 2 duplicates into 80 training points" }).click();
  await expect(page.getByText("Duplicates turned into training points.")).toBeVisible();
  await page.getByRole("button", { name: "Upgrade to level 1" }).click();
  await expect(page.getByText("Test Player upgraded.")).toBeVisible();
  expect(sent).toEqual([{}, { to_level: 1 }]);
});
