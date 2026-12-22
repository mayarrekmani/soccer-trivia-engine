import { answer, clean, expect, startWho, test } from "./helpers";

test("R440 R442 a first answer earns a trophy with a toast and moves the quests", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target);
  await expect(page.getByText("Achievement: Off the mark")).toBeVisible();
  await expect(page.getByRole("link", { name: /Quests: \d\/3 done today/ })).toBeAttached();
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Your progress details" })).toContainText("Latest achievements");
  await page.goto("/profile");
  await expect(page.getByRole("heading", { name: /^Trophy case: [1-9]/ })).toBeVisible();
  await clean(page);
});
