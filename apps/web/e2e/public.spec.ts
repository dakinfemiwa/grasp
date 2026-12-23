import { expect, test } from "@playwright/test";

test("the sign-up page renders with the Grasp shell", async ({ page }) => {
  await page.goto("/sign-up");
  await expect(page.getByRole("link", { name: "Grasp" })).toBeVisible();
  await page.getByLabel("Date of birth").fill("2008-05-01");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Create your account")).toBeVisible({ timeout: 20_000 });
});

test("an under-13 never sees the account form", async ({ page }) => {
  await page.goto("/sign-up");
  await page.getByLabel("Date of birth").fill(`${new Date().getFullYear() - 9}-01-01`);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.locator("main").getByRole("alert")).toContainText("can’t create a Grasp account");
  await page.reload();
  await expect(page.getByLabel("Date of birth")).toHaveCount(0);
});

test("the legal pages are public and linked from the footer", async ({ page }) => {
  await page.goto("/terms");
  const footer = page.getByRole("navigation", { name: "Legal" });
  for (const name of ["Privacy policy", "Cookie policy", "Terms and conditions"]) {
    await footer.getByRole("link", { name }).click();
    await expect(page.getByRole("heading", { level: 1, name })).toBeVisible({ timeout: 30_000 });
  }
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
