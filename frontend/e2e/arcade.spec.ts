import { clean, expect, test } from "./helpers";

test("R440 R442 a new player: play random, first reward, then Enter for the next round", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Play random" }).click();
  await expect(page).toHaveURL(/\/who$/);
  await page.getByRole("button", { name: "Give up" }).click();
  const reward = page.getByTestId("reward");
  await expect(reward).toContainText("XP");
  await clean(page);
  await expect(page.getByRole("button", { name: "Next round" })).toBeEnabled();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Give up" })).toBeVisible();
  await expect(reward).toHaveCount(0);
});

test("R442 the hub shows level, stats and new-mode tags", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Your progress details" })).toContainText("Level 1, Rookie");
  await expect(page.getByText("New!").first()).toBeVisible();
  await clean(page);
});

test("R442 the chosen difficulty is remembered", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByLabel("Easy")).toBeChecked(); // a new player
  const saved = page.waitForResponse("**/progress/difficulty");
  await page.getByLabel("Hard").check();
  await saved;
  await page.goto("/who");
  await expect(page.getByLabel("Hard")).toBeChecked();
});
