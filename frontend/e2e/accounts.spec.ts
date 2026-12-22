import { answer, clean, expect, startWho, test } from "./helpers";

const PASSWORD = "a long test password";

test("R440 R442 sign up, score, see the board, change the password and delete", async ({ page, context }, info) => {
  const name = `fan_${info.project.name}_${info.retry}`;
  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  const cookie = (await context.cookies()).find((c) => c.name === "sid");
  expect(cookie).toMatchObject({ httpOnly: true, secure: true, sameSite: "Lax", domain: "localhost" });

  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Log in" })).toBeVisible();
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();

  const target = await startWho(page);
  await page.waitForTimeout(2200); // faster answers do not count on the leaderboard
  await answer(page, target);
  await expect(page.getByTestId("reward")).toContainText("XP");

  await page.goto("/leaderboard");
  await page.getByLabel("Mode", { exact: true }).selectOption("player_identification");
  const row = page.getByRole("row", { name: new RegExp(`${name} \\(you\\)`) });
  await expect(row).toBeVisible();
  await page.getByLabel("All-time").check();
  await expect(row).toBeVisible();
  await clean(page);

  await page.goto("/account");
  await expect(page.getByRole("rowheader", { name: "Who's That Player?" })).toBeVisible();
  await clean(page);
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("status").filter({ hasText: "logged out" })).toBeVisible();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill("not the password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Wrong username or password." })).toBeVisible();
  await clean(page);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();

  await page.getByLabel("Current password").fill(PASSWORD);
  await page.getByLabel("New password").fill("another long password");
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Password changed." })).toBeVisible();
  await page.getByLabel("Password, to confirm").fill("another long password");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await expect(page.getByRole("status").filter({ hasText: "deleted" })).toBeVisible();
  await page.goto("/leaderboard");
  await page.getByLabel("Mode", { exact: true }).selectOption("player_identification");
  await expect(page.getByRole("row", { name: new RegExp(name) })).toHaveCount(0);
});

for (const width of [768, 992, 1280]) {
  test(`R442 the header fits at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/account");
    await expect(page.getByRole("link", { name: "Leaderboard" }).first()).toBeAttached();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });
}
