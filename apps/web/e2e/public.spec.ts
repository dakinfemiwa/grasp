import { expect, test } from "@playwright/test";

test("the sign-up page renders with the Grasp shell", async ({ page }) => {
  await page.goto("/sign-up");
  await expect(page.getByRole("link", { name: "Grasp" })).toBeVisible();
  await expect(page.getByText("Create your account")).toBeVisible({ timeout: 20_000 });
});

for (const path of ["/", "/practice", "/progress", "/workings"]) {
  test(`signed-out visitors to ${path} are sent to sign in`, async ({ page }) => {
    await page.goto(path);
    await expect(page).toHaveURL(/sign-in/, { timeout: 20_000 });
  });
}

test("the API refuses unauthenticated workings requests", async ({ request }) => {
  const r = await request.post("http://localhost:8100/api/v1/workings/attempts", { data: {} });
  expect(r.status()).toBe(401);
});
