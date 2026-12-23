import { expect, test } from "@playwright/test";

import { signIn, TEST_USER } from "./helpers";

test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");
test.describe.configure({ timeout: 90_000 });

test("practice gives a question without asking the student to choose a model", async ({ page }) => {
  await signIn(page);
  await page.goto("/practice");
  await expect(page.getByRole("combobox")).toHaveCount(0);
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page.getByRole("button", { name: "Check my answer" })).toBeVisible();
  const first = await page.locator("p.font-serif.text-xl").innerText();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.locator("p.font-serif.text-xl")).not.toHaveText(first);
});
