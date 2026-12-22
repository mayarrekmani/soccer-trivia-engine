import { answer, clean, expect, startWho, test } from "./helpers";

test("R442 the Hall of Fame shows records and the leaderboards; history lists the round", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1100);
  await answer(page, target);
  await expect(page.getByTestId("reward")).toBeVisible();
  await page.goto("/history");
  await expect(page.getByRole("row", { name: /Who's That Player\? .* Finished/ })).toBeVisible();
  await clean(page);
  await page.goto("/hall");
  await expect(page.getByRole("row", { name: /Who's That Player\? 1 1 / })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Leaderboards" })).toBeVisible();
  await clean(page);
});
