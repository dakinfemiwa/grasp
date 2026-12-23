import { expect, type Page, test } from "@playwright/test";

import { enterLine, signIn, TEST_USER } from "./helpers";

test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");
// Several navigations each, and the dev server compiles pages on first visit.
test.describe.configure({ timeout: 90_000 });

/** Starts an equation question whose bracket has a factor above 1, so dropping it is a real slip. */
async function startBracketQuestion(page: Page) {
  for (let i = 0; i < 6; i++) {
    await page.goto("/practice/linear-equations");
    await page.getByRole("button", { name: "Start a question" }).click();
    await expect(page).toHaveURL(/attempt=\d+/);
    const prompt = await page.locator("p.font-serif").first().innerText();
    const m = prompt.match(/Solve (\d+)\(x ([+-]) (\d+)\) = (-?\d+)\./);
    if (m && Number(m[1]) > 1) return { a: m[1], sign: m[2], b: m[3], c: m[4] };
  }
  throw new Error("no question with a factor above 1");
}

async function turnAdaptiveOn(page: Page) {
  await page.goto("/settings");
  await expect(page.getByRole("status")).toContainText("Adaptive practice is");
  const on = page.getByRole("button", { name: "Turn on" });
  if (await on.isVisible()) await on.click();
  await expect(page.getByRole("status")).toContainText("Adaptive practice is on.");
}

test("with adaptive practice off, nothing is estimated or recommended", async ({ page }) => {
  await signIn(page);
  await page.goto("/settings");
  await expect(page.getByRole("status")).toContainText("Adaptive practice is off.");
  await page.goto("/practice/linear-equations");
  await expect(page.getByRole("button", { name: "Start a question" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Practise something next" })).toHaveCount(0);
  await page.goto("/progress");
  await expect(page.getByRole("link", { name: "Turn it on in Settings" })).toBeVisible();
});

test("a recommended question opens and its evidence shows as cautious labels", async ({ page }) => {
  await signIn(page);
  await turnAdaptiveOn(page);
  await page.goto("/practice/linear-equations");
  await page.getByRole("button", { name: "Practise something next" }).click();
  await expect(page).toHaveURL(/attempt=\d+/);
  await enterLine(page, "0", 1); // the first recommendation for a new student is an expression question
  await page.goto("/progress");
  const skills = page.getByRole("region", { name: "Skills" });
  await expect(skills.getByText("not a grade", { exact: false })).toBeVisible();
  await expect(skills.getByText("Not enough to say yet").first()).toBeVisible();
  await expect(skills).not.toContainText("%");
});

test("a hint is offered only after the same slip on two questions", async ({ page }) => {
  await signIn(page);
  await turnAdaptiveOn(page);
  const hint = page.getByRole("button", { name: "Show the hint" });
  const first = await startBracketQuestion(page);
  await enterLine(page, `${first.a}x ${first.sign} ${first.b} = ${first.c}`, 1);
  await expect(hint).toHaveCount(0);
  const second = await startBracketQuestion(page);
  await enterLine(page, `${second.a}x ${second.sign} ${second.b} = ${second.c}`, 1);
  await hint.click();
  await expect(page.getByRole("complementary", { name: "Hint" })).toBeVisible();
  const before = page.url();
  await page.getByRole("button", { name: "Try a new one on your own" }).click();
  await expect(page).not.toHaveURL(before);
  await expect(page.getByRole("complementary", { name: "Hint" })).toHaveCount(0);
});

test("an operation can be picked from the list", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice/expanding-brackets");
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page).toHaveURL(/attempt=\d+/);
  await page.getByLabel("Operation").selectOption("algebra.expand_brackets");
  await enterLine(page, "0", 1);
  await expect(page.getByRole("list", { name: "Your lines" })).toContainText("You said: expand brackets");
});
