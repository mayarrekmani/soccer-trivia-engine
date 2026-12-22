import { clean, expect, test } from "./helpers";

test("R400 R401 home shows the soccer name, footer and data date", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Soccer Trivia Engine");
  await expect(page.locator("footer")).toContainText("Not affiliated with FIFA, UEFA");
  await expect(page.locator("footer")).toContainText("Data updated");
  await expect(page.locator("body")).not.toContainText(/NFL/i);
  await expect(page.locator("main").getByRole("link")).toHaveCount(4);
});

test("R402 no accessibility violations, no sideways scroll", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("Data updated");
  await clean(page);
});
