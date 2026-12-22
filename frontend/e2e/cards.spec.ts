import { clean, expect, start, test } from "./helpers";

test("R450 a new player has no cards; the free Starter waits until it is opened", async ({ page }) => {
  await page.goto("/collection");
  await expect(page.getByRole("heading", { name: /^Album: 0 of \d+ cards$/ })).toBeVisible();
  await page.goto("/");
  await page.getByRole("link", { name: "Open your first pack!" }).click();
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open your Starter pack" })).toHaveCount(0);
  await page.getByRole("button", { name: "Skip" }).click();
  const names = await page.locator(".pack-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-name")!));
  await clean(page);
  await page.goto("/collection");
  await expect(page.getByRole("heading", { name: new RegExp(`^Album: ${new Set(names).size} of`) })).toBeVisible();
  await clean(page);

  await start(page, "/who"); // suggestions mark the players whose card you own
  await page.getByRole("combobox", { name: "Your answer" }).fill(names[0]);
  await expect(page.getByRole("option", { name: new RegExp(`${names[0]}.*Card`) }).first()).toBeVisible();
});

test("R451 the reward shows the coins a round paid and the daily cap left", async ({ page }) => {
  await page.goto("/who", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Start round" }).click();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByTestId("reward")).toContainText(/coins\. \d+ more can be earned today/);
});
