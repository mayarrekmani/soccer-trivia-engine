import { readFileSync } from "node:fs";
import { clean, expect, test } from "./helpers";

test("R460 a card turns over by click, F or button and credits its photo", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/ultimate");
  await page.locator("button.utile").first().click();
  const card = page.getByRole("dialog");
  const turn = card.getByRole("button", { name: "Turn card over (F)" });
  await expect(card.locator(".ucard-front")).toContainText("Photo: Fixture Author");
  await expect(turn).toHaveAttribute("aria-pressed", "false");
  await page.keyboard.press("f");
  await expect(turn).toHaveAttribute("aria-pressed", "true");
  await expect(card.getByRole("region", { name: /statistics/ })).toContainText("top-five league");
  await clean(page);
  await card.locator(".ucard-turn").click();
  await expect(turn).toHaveAttribute("aria-pressed", "false");
  await turn.press("Enter");
  await expect(turn).toHaveAttribute("aria-pressed", "true");
});

test("R461 R462 the starter cards fill numbered slots and a squad, with a drawn image", async ({ page }) => {
  await page.goto("/packs");
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await page.getByRole("button", { name: "Skip" }).click();
  await page.getByRole("link", { name: "Stick them in your album" }).click();
  await expect(page.getByRole("heading", { name: /^Album: 5 of \d+ cards$/ })).toBeVisible();
  await expect(page.locator(".sticker-slot.fresh").first()).toBeVisible();
  await clean(page);
  await expect(page.locator(".slot-no").first()).toHaveText(/^\d+$/);
  const title = await page.locator(".album-page h2").innerText();
  // arrow keys keep working after the focused sticker's page has turned
  const atEnd = (await page.getByRole("button", { name: "Next page" }).getAttribute("aria-disabled")) === "true";
  await page.locator(".slot-open").first().focus();
  await page.keyboard.press(atEnd ? "ArrowLeft" : "ArrowRight");
  await expect(page.locator(".album-page h2")).not.toHaveText(title);
  await page.keyboard.press(atEnd ? "ArrowRight" : "ArrowLeft");
  await expect(page.locator(".album-page h2")).toHaveText(title);
  await page.getByRole("button", { name: atEnd ? "Previous page" : "Next page" }).click();
  await expect(page.locator(".album-page h2")).not.toHaveText(title);
  await page.getByLabel("Show only missing").check();
  await expect(page.locator(".sticker-slot:not(.missing)")).toHaveCount(0);
  await expect(page.getByRole("status").filter({ hasText: /\d+ missing/ })).toBeVisible();

  await page.goto("/squad");
  await expect(page.getByRole("heading", { name: "Squad: 0 overall" })).toBeVisible();
  const flex = page.getByRole("combobox", { name: /^FLEX/ });
  const keeper = await page.getByRole("combobox", { name: /^GK/ }).locator("option").count();
  const first = await flex.locator("option").nth(1).getAttribute("value");
  expect(first, `starter has no outfield card, ${keeper} keeper options`).toBeTruthy();
  await flex.selectOption(first!);
  await page.getByRole("button", { name: "Save squad" }).click();
  await expect(page.getByText("Squad saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("combobox", { name: /^FLEX/ })).toHaveValue(first!);
  await clean(page);
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download squad image" }).click();
  const png = readFileSync((await (await download).path())!);
  expect(png.subarray(1, 4).toString()).toBe("PNG");
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1080, 1350]);
});
