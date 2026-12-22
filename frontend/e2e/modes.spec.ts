import { API } from "./env";
import { clean, expect, record, start, test } from "./helpers";

const over = (page: import("@playwright/test").Page) => page.getByRole("region", { name: "Round over" });

test("R420 R424 photo round on easy: four choices, credit shown, Commons link after the reveal", async ({ page }) => {
  await start(page, "/who", "Easy");
  await expect(page.getByRole("img", { name: "Photo of the mystery player" })).toBeVisible();
  await expect(page.locator("figcaption")).toHaveText("Photo: Fixture Author, CC0");
  const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  await clean(page);
  for (let i = 0; i < 3 && !(await over(page).isVisible()); i++) {
    await choices.nth(i).click();
    await expect(page.locator("p.status")).not.toBeEmpty();
    await expect(choices.first().or(over(page))).toBeVisible();
    await expect(page.locator("button:disabled")).toHaveCount(0);
  }
  await expect(over(page).getByRole("link", { name: "View on Wikimedia Commons" })).toBeVisible();
  await clean(page);
});

test("R420 R425 photo round sends no answer before the reveal", async ({ page }) => {
  const sent = record(page, API);
  await start(page, "/who");
  await expect(page.getByRole("combobox")).toBeVisible();
  const before = await sent();
  expect(before).not.toMatch(/wikimedia|File:|"reveal":\{/);
  await page.getByRole("button", { name: "Give up" }).click();
  const name = await over(page).getByRole("heading", { level: 3 }).innerText();
  expect(before).not.toContain(name);
});

test("R420 without photos the page says so", async ({ page }) => {
  await page.route("**/game/generate", (r) => r.fulfill({ status: 503, json: { detail: "No licensed player photos are loaded yet." }, headers: { "Access-Control-Allow-Origin": "*" } }));
  await start(page, "/who");
  await expect(page.getByRole("alert").filter({ hasText: "Photo rounds are not open yet" })).toBeVisible();
  await clean(page);
});

test("R421 R425 career detective releases clues one at a time, then reveals", async ({ page }) => {
  await start(page, "/detective");
  const clues = page.locator("ol.clues > li");
  await expect(clues).toHaveCount(1);
  await page.getByRole("button", { name: "Next clue" }).click();
  await expect(clues).toHaveCount(2);
  await page.getByRole("combobox").fill("Alo");
  await page.getByRole("option").first().click();
  await expect(page.locator("p.status")).not.toBeEmpty();
  await clean(page);
  if (!(await over(page).isVisible())) await page.getByRole("button", { name: "Give up" }).click();
  await expect(over(page).getByRole("table")).toBeVisible();
  await clean(page);
});

test("R422 R424 grid takes a guess and reveals players who fit", async ({ page }) => {
  await start(page, "/grid", "Easy");
  const squares = page.getByRole("button", { name: /: empty/ });
  await expect(squares).toHaveCount(9);
  await squares.first().click();
  await page.getByRole("combobox").fill("Alo");
  await page.getByRole("option").first().click();
  await expect(page.locator("p.status")).toContainText(/Correct|does not meet/);
  await expect(page.getByText("8 guesses left.")).toBeVisible();
  await clean(page);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(over(page).getByRole("heading", { name: "Some who fit" })).toBeVisible();
  await clean(page);
});

test("R423 R425 connections marks no answer before the guess, then reveals it", async ({ page }) => {
  const sent = record(page, API);
  await start(page, "/connections", "Hard");
  const options = page.getByRole("group", { name: "What connects them" }).getByRole("button");
  await expect(options).toHaveCount(4);
  await expect(page.locator(".faces li")).toHaveCount(4);
  expect(await sent()).not.toMatch(/"connection":"|"reveal":\{/);
  await clean(page);
  await options.first().click();
  await expect(over(page)).toContainText("The connection:");
  await clean(page);
});
