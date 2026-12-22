import type { Page } from "@playwright/test";
import { API } from "./env";
import { clean, expect, start, test } from "./helpers";

const over = (page: Page) => page.getByRole("region", { name: "Round over" });
const spin = (page: Page) => page.getByRole("button", { name: "Spin the wheel" });

async function draft(page: Page) {
  await page.goto("/dreamteam");
  await page.getByLabel("Easy").check();
  const started = page.waitForResponse("**/dreamteam/spin/start");
  await page.getByRole("button", { name: "Start the draft" }).click();
  const body = await (await started).json();
  await expect(spin(page)).toBeFocused();
  return body;
}

test("R430 R431 R432 draft: keyboard spin lands on the server's wedge, a pick, then a grade", async ({ page }) => {
  const { wheel, constraint, challenge_id } = await draft(page);
  expect(await page.locator(".slot strong").allInnerTexts()).toEqual(["GK", "DEF", "DEF", "MID", "MID", "FWD", "FWD", "FLEX"]);
  await clean(page);
  const t = Date.now();
  await page.keyboard.press("Enter");
  const landed = page.getByRole("heading", { name: `Pick 1: ${constraint.label}` });
  await expect(landed).toBeFocused();
  expect(Date.now() - t).toBeLessThan(4000); // 2.4 s of spin plus test overhead
  await expect(page.locator(".prize .winner strong")).toHaveText(wheel.wedges[wheel.landed].label);
  await clean(page);

  // the server's own search says who fits which slot
  let found: { slot: number; q: string; name: string } | undefined;
  for (const [i, slot] of ["GK", "DEF1", "MID1", "FWD1"].entries()) {
    for (const q of ["Alo", "Bra", "Car", "Dav", "Eri", "Fer", "Gar", "Har", "San", "Mar", "son", "Pla"]) {
      const hits = await (await page.request.get(`${API}/dreamteam/search?challenge_id=${challenge_id}&slot=${slot}&q=${q}`)).json();
      if (hits.length) { found = { slot: [0, 1, 3, 5][i], q, name: hits[0].name }; break; }
    }
    if (found) break;
  }
  expect(found).toBeTruthy();
  await page.locator(".slot input").nth(found!.slot).check();
  await page.getByRole("combobox").fill(found!.q);
  await page.getByRole("option").filter({ hasText: found!.name }).first().click();
  await expect(page.locator("p.status")).toContainText("% of the best there");
  await expect(page.getByText("Lineup, 1 of 8")).toBeVisible();
  await clean(page);

  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: /^Grade / })).toBeFocused();
  await expect(page.getByRole("table")).toHaveCount(2);
  await clean(page);
});

test("R432 reduced motion shows the result without spinning, also on a re-spin", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await draft(page);
  await page.keyboard.press("Enter");
  await expect(page.locator(".prize .winner strong")).toBeVisible({ timeout: 500 });
  expect(await page.locator(".prize .turn").evaluate((g) => (g as SVGElement).style.transition)).toBe("none");
  await page.getByRole("button", { name: "Re-spin (2 left)" }).click();
  await expect(page.getByRole("button", { name: "Re-spin (1 left)" })).toBeEnabled();
  await clean(page);
});

test("R433 endless: passing three times ends the run", async ({ page }) => {
  await page.goto("/endless");
  await clean(page);
  await page.getByRole("button", { name: "Start run" }).click();
  const lives = page.getByLabel("Run", { exact: true });
  for (let left = 2; left >= 0; left--) {
    await page.getByRole("button", { name: "Pass (costs a life)" }).click();
    await expect(lives).toContainText(`${left}/3`);
    await clean(page);
    if (left) await page.getByRole("button", { name: "Next question" }).click();
  }
  await expect(over(page)).toContainText("Run over:");
  await page.getByRole("button", { name: "New run" }).click();
  await expect(lives).toContainText("3/3");
});

test("R434 daily: three rounds, then done, also after a reload", async ({ page }) => {
  await page.goto("/daily");
  for (let i = 1; i <= 3; i++) {
    await page.getByRole("button", { name: `Play round ${i}` }).click();
    await page.getByRole("button", { name: "Give up" }).click();
    await expect(over(page)).toBeVisible();
    await clean(page);
    await page.getByRole("button", { name: "Continue" }).click();
  }
  await expect(page.getByRole("heading", { name: "Done for today" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Done for today" })).toBeVisible();
  await expect(page.getByRole("list", { name: "Today's rounds" })).toContainText("Missed");
  await clean(page);
});

test("R435 milestones: a guess, then the reveal names players who reached it", async ({ page }) => {
  await start(page, "/milestones", "Easy");
  await expect(page.getByRole("heading", { level: 2 })).toContainText("league goals in one season");
  await page.getByRole("combobox").fill("Nobody Atall");
  await page.getByRole("combobox").press("Enter");
  await expect(page.locator("p.status")).toContainText("No player goes by that name.");
  await clean(page);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(over(page)).toContainText("Some who fit:");
  await clean(page);
});

test("R433 endless: a fast or unrefreshed Next after the last life keeps the summary", async ({ page }) => {
  await page.route("**/endless/state", (r) => r.abort());
  await page.goto("/endless");
  await page.getByRole("button", { name: "Start run" }).click();
  for (let i = 0; i < 3; i++) {
    await page.getByRole("button", { name: "Pass (costs a life)" }).click();
    await expect(over(page)).toBeVisible();
    await page.getByRole("button", { name: "Next question" }).click();
  }
  await expect(over(page)).toContainText("Run over:");
  await expect(page.getByRole("alert").filter({ hasText: /./ })).toHaveCount(0);
});

test("R421 detective: a reload with every clue out leaves Next clue disabled", async ({ page }) => {
  await page.goto("/daily");
  await page.getByRole("button", { name: "Play round 1" }).click();
  await page.getByRole("button", { name: "Give up" }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Play round 2" }).click();
  const next = page.getByRole("button", { name: "Next clue" });
  const last = page.getByText("That was the last clue.");
  const clues = page.locator("ol.clues > li");
  for (let n = 2; !(await last.isVisible()); n++) {
    await next.click();
    await expect(clues).toHaveCount(n);
  }
  await page.reload();
  await page.getByRole("button", { name: "Play round 2" }).click();
  await expect(last).toBeVisible();
  await expect(next).toHaveAttribute("aria-disabled", "true");
});
