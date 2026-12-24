import { expect, test } from "@playwright/test";

import { signIn, TEST_USER } from "./helpers";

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
  expect(hrefs).toHaveLength(13);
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

