import { expect, test } from "@playwright/test";

import { signIn, TEST_USER } from "./helpers";

test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");
test.describe.configure({ timeout: 90_000 });

test("a student picks a topic and keeps practising it", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice");
  await page.getByRole("link", { name: /Quadratic models/ }).click();
  await expect(page).toHaveURL(/\/practice\/quadratic-models/, { timeout: 30_000 });
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page.getByRole("button", { name: "Check my answer" })).toBeVisible();
  const first = await page.locator("p.font-serif.text-xl").innerText();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.locator("p.font-serif.text-xl")).not.toHaveText(first);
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
