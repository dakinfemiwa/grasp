import { expect, test } from "@playwright/test";

import { questionText, signIn, TEST_USER } from "./helpers";

test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");
test.describe.configure({ timeout: 90_000 });

test("a student picks a topic and keeps practising it", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice");
  await page.getByRole("listitem").getByRole("link", { name: /Quadratic models/ }).click();
  await expect(page).toHaveURL(/\/practice\/quadratic-models/, { timeout: 30_000 });
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page.getByRole("button", { name: "Check my answer" })).toBeVisible();
  const first = await page.getByTestId("question-prompt").innerText();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByTestId("question-prompt")).not.toHaveText(first);
});

test("the overview is about the account and lists recent topics", async ({ page }) => {
  await signIn(page);
  // Earlier tests share the account, so set the choice this test is about.
  await page.goto("/settings");
  await expect(page.getByRole("status")).toContainText("Adaptive practice is");
  const off = page.getByRole("button", { name: "Turn off and delete estimates" });
  if (await off.isVisible()) await off.click();
  await expect(page.getByRole("status")).toContainText("Adaptive practice is off.");
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("Mathematical modelling");
  await expect(page.locator("main")).toContainText("Grasp is not estimating your confidence.");
});

test("every topic on the menu opens and gives a question", async ({ page }) => {
  test.setTimeout(400_000);
  await signIn(page);
  await page.goto("/practice");
  const links = page.locator('main a[href^="/practice/"]');
  await expect(links.first()).toBeVisible({ timeout: 45_000 });
  const hrefs = [...new Set(await links.evaluateAll((all) => all.map((a) => a.getAttribute("href")!)))];
  expect(hrefs).toHaveLength(16);
  for (const href of hrefs) {
    await page.goto("/practice");
    await page.locator(`main a[href="${href}"]`).first().click();
    await expect(page).toHaveURL(new RegExp(`${href}$`), { timeout: 45_000 });
    await page.getByRole("button", { name: "Start a question" }).click();
    await expect(page.getByRole("button", { name: /Check my answer|Check this line/ })).toBeVisible({ timeout: 45_000 });
  }
});

test("a student can focus on one level", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice");
  await page.getByText("GCSE", { exact: true }).first().click();
  await expect(page.getByRole("listitem").getByRole("link", { name: /Differentiation/ })).toHaveCount(0);
  await expect(page.getByRole("listitem").getByRole("link", { name: /Percentages/ })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("radio", { name: "GCSE" })).toBeChecked();
  await page.getByText("All", { exact: true }).click();
  await expect(page.getByRole("listitem").getByRole("link", { name: /Differentiation/ })).toBeVisible();
});

test("a student can download their data, and deleting needs the typed word", async ({ page }) => {
  await signIn(page);
  await page.goto("/settings");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download my data" }).click();
  expect((await download).suggestedFilename()).toBe("grasp-my-data.json");
  await expect(page.getByRole("button", { name: "Delete my account" })).toBeDisabled();
});


test("a topic with several question types moves between them", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice/quadratic-equations");
  await page.getByRole("button", { name: "Start a question" }).click();
  const kinds = new Set<string>();
  let mistakeSeen = false;
  for (let i = 0; i < 25 && !(mistakeSeen && kinds.size >= 3); i++) {
    const prompt = await questionText(page);
    kinds.add(prompt.split(" ").slice(0, 3).join(" "));
    if (prompt.includes("Here is their working")) {
      mistakeSeen = true;
      expect(prompt).toMatch(/\nLine 1: .+\nLine 2: .+\nLine 3: .+\n/); // one line each
      await page.getByText("Line 2", { exact: true }).click();
      await page.getByRole("button", { name: "Check my answer" }).click();
      await expect(page.getByRole("heading", { name: "Feedback" })).toBeFocused();
      if (process.env.E2E_SHOT) await page.screenshot({ path: process.env.E2E_SHOT, fullPage: true });
    }
    const next = page.waitForResponse((r) => r.url().endsWith("/practice/instances") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Next question" }).click();
    await next;
    await expect(page.getByRole("button", { name: "Check my answer" })).toBeEnabled();
  }
  expect(mistakeSeen).toBe(true);
  expect(kinds.size).toBeGreaterThanOrEqual(3);
});

test("graph questions show a graph and the same points as a table", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice/quadratic-graphs");
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page.getByRole("img", { name: /a curve on x and y axes/ }).first()).toBeVisible();
  await page.getByText(/as a table$/).first().click();
  expect(await page.getByRole("table").first().getByRole("row").count()).toBeGreaterThan(3);
});

test("mixed practice asks for two topics and does not name the skill first", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice/mixed");
  const start = page.getByRole("button", { name: "Start mixed practice" });
  await expect(start).toBeDisabled({ timeout: 45_000 });
  await page.getByRole("checkbox", { name: "Integration" }).check();
  await page.getByRole("checkbox", { name: "Quadratic equations" }).check();
  await start.click();
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page.getByTestId("question-prompt")).toBeVisible({ timeout: 45_000 });
  await expect(page.getByText("Integrate a polynomial")).toHaveCount(0);
  await expect(page.getByText("Quadratics", { exact: true })).toHaveCount(0);
});
