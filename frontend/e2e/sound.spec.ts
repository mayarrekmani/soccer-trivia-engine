import type { Page } from "@playwright/test";
import { expect, start, test } from "./helpers";

type Counts = { notes: number; buzz: number };

/** Counts the oscillators started and the vibrations asked for. */
async function spy(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { counts: Counts };
    w.counts = { notes: 0, buzz: 0 };
    const start = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function (when?: number) { w.counts.notes++; start.call(this, when); };
    Object.defineProperty(navigator, "vibrate", { value: () => { w.counts.buzz++; return true; }, configurable: true });
  });
}
const counts = (page: Page) => page.evaluate(() => (window as unknown as { counts: Counts }).counts);
const over = (page: Page) => page.getByRole("region", { name: "Round over" });

async function giveUp(page: Page) {
  await start(page, "/who");
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(over(page)).toBeVisible();
}

test("R442 sounds play by default, and mute is remembered", async ({ page }) => {
  await spy(page);
  await giveUp(page);
  await expect.poll(async () => (await counts(page)).notes).toBeGreaterThan(0);
  expect((await counts(page)).buzz).toBeGreaterThan(0);
  const toggle = page.getByRole("button", { name: "Sound", exact: true });
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await toggle.click();
  await page.reload();
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await giveUp(page);
  expect(await counts(page)).toEqual({ notes: 0, buzz: 0 });
});

test("R442 the vibrate switch is separate from sound, and reduced motion stops vibration", async ({ page }) => {
  await spy(page);
  await page.goto("/");
  const buzz = page.getByRole("button", { name: "Vibrate" });
  await buzz.click();
  await expect(buzz).toHaveAttribute("aria-pressed", "false");
  await giveUp(page);
  await expect.poll(async () => (await counts(page)).notes).toBeGreaterThan(0);
  expect((await counts(page)).buzz).toBe(0);
  await buzz.click();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await giveUp(page);
  expect((await counts(page)).buzz).toBe(0);
});
