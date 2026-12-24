import { expect, test } from "@playwright/test";

import { enterLine, routes, startQuestion, TEST_USER } from "./helpers";

// These need a Clerk test user in the development instance: see README.
test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");

test("solving by dividing first earns 3 of 3", async ({ page }) => {
  const q = await startQuestion(page);
  const lines = routes(q).divideFirst;
  for (const [i, line] of lines.entries()) await enterLine(page, line, i + 1);
  await page.getByRole("button", { name: "I’m finished" }).click();
  await expect(page.getByText("You reached the solution.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Result" })).toBeVisible();
  await expect(page.getByText("3 / 3")).toBeVisible();
});

test("solving by expanding first also earns 3 of 3", async ({ page }) => {
  const q = await startQuestion(page);
  for (const [i, line] of routes(q).expandFirst.entries()) await enterLine(page, line, i + 1);
  await page.getByRole("button", { name: "I’m finished" }).click();
  await expect(page.getByText("3 / 3")).toBeVisible();
});

test("a wrong line is flagged without revealing the answer", async ({ page }) => {
  const q = await startQuestion(page);
  await enterLine(page, `x + ${q.b} = ${q.c}`, 1); // forgets to divide: changes the solutions
  const list = page.getByRole("list", { name: "Your lines" });
  await expect(list.getByText("Changes the solutions")).toBeVisible();
  await expect(page.locator("main")).not.toContainText(`x = ${q.x}`);
});

test("working is kept when the page is reloaded", async ({ page }) => {
  const q = await startQuestion(page);
  const first = routes(q).divideFirst[0];
  await enterLine(page, first, 1);
  await page.reload();
  await expect(page.getByRole("list", { name: "Your lines" })).toContainText(first.replace(/-/g, "\u2212"));
});

test("finishing closes the form and keeps the result on reload", async ({ page }) => {
  const q = await startQuestion(page);
  await enterLine(page, routes(q).divideFirst[0], 1);
  await page.getByRole("button", { name: "I’m finished" }).click();
  await expect(page.getByRole("heading", { name: "Result" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Check this line" })).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Result" })).toBeVisible();
});

test("a line can be entered with the keyboard alone", async ({ page }) => {
  const q = await startQuestion(page);
  await page.getByLabel("Line 1").focus();
  await page.keyboard.type(routes(q).divideFirst[0]);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("list", { name: "Your lines" }).locator("li")).toHaveCount(2);
});

test("unreadable input shows a message and stores nothing", async ({ page }) => {
  await startQuestion(page);
  await page.getByLabel("Line 1").fill("import Mathlib");
  await page.getByRole("button", { name: "Check this line" }).click();
  await expect(page.locator("main").getByRole("alert")).toBeVisible();
  await expect(page.getByRole("list", { name: "Your lines" }).locator("li")).toHaveCount(1);
});
