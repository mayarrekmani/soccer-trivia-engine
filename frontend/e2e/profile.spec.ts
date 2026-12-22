import { clean, expect, test } from "./helpers";

test("R441 the number is validated and locked parts wait for their level", async ({ page }) => {
  await page.goto("/profile");
  await page.getByLabel("Jersey number").fill("100");
  await expect(page.getByLabel("Jersey number")).toHaveValue("10"); // two characters at most
  await page.getByLabel("Nickname").fill("adm1n");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "nickname" })).toBeVisible();
  await page.getByLabel("Nickname").fill("Big_Tuna");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Big_Tuna" })).toBeVisible();
  await expect(page.locator(".hud .avatar")).toContainText("10");
  await expect(page.getByLabel(/\(level 2\)/).first()).toBeDisabled();
  await clean(page);
});

test("R441 club and number are saved, survive a reload, sign-up and log-in", async ({ page }, info) => {
  const name = `kit_${info.project.name}_${info.retry}`, password = "a long test password";
  const club = page.getByLabel("Favorite club");
  const check = async (number: string, team: string) => {
    await page.goto("/profile");
    await expect(page.getByLabel("Jersey number")).toHaveValue(number);
    await expect(club.locator("option:checked")).toHaveText(team);
  };
  const choose = async (number: string, team: string) => {
    await page.getByLabel("Jersey number").fill(number);
    await club.selectOption({ label: team });
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("Saved.")).toBeVisible();
  };
  await page.goto("/profile");
  await expect(club.locator("option").nth(2)).toBeAttached();
  const [first, second] = (await club.locator("option").allTextContents()).slice(1);
  await choose("00", first);
  const me = page.getByRole("link", { name: /Edit profile/ });
  await expect(me).toHaveAttribute("title", new RegExp(first));
  await check("00", first);

  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await check("00", first); // imported
  await choose("7", second);
  await check("7", second);

  await page.goto("/account");
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Log in" })).toBeVisible();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await check("7", second);
  await choose("12", "None");
  await check("12", "None");
});
