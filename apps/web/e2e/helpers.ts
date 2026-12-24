import { clerk, setupClerkTestingToken } from "@clerk/testing/playwright";
import { expect, type Page } from "@playwright/test";

export const TEST_USER = process.env.E2E_CLERK_USER;
const TEST_PASSWORD = process.env.E2E_CLERK_USER_PASSWORD;

/** Signs in as the Clerk test user (username + password from .env.local; never printed). */
export async function signIn(page: Page) {
  await setupClerkTestingToken({ page });
  await page.goto("/sign-in");
  await clerk.signIn({
    page,
    signInParams: { strategy: "password", identifier: TEST_USER!, password: TEST_PASSWORD! },
  });
  await agreeIfAsked(page);
}

/** The test database starts empty, so the first signed-in test meets the agreement pop-up. */
async function agreeIfAsked(page: Page) {
  await page.goto("/");
  const agree = page.getByRole("button", { name: "Agree and continue" });
  await expect(agree.or(page.getByRole("link", { name: "Overview" }))).toBeVisible({ timeout: 45_000 });
  if (!(await agree.isVisible())) return;
  await expect(agree).toBeDisabled();
  await page.getByLabel("Date of birth").fill("2008-05-01");
  for (const box of await page.getByRole("checkbox").all()) await box.check();
  await agree.click();
  await expect(page.getByRole("link", { name: "Overview" })).toBeVisible();
}

/** The question as plain text. It is typeset with a true minus sign, which the tests read as a hyphen. */
export async function questionText(page: Page) {
  return (await page.getByTestId("question-prompt").innerText()).replace(/\u2212/g, "-").replace(/\u00a0/g, " ");
}

export async function startQuestion(page: Page) {
  await signIn(page);
  await page.goto("/practice/linear-equations");
  await page.getByRole("button", { name: "Start a question" }).click();
  await expect(page).toHaveURL(/attempt=\d+/);
  const prompt = await questionText(page);
  const m = prompt.match(/Solve (\d+)\(x ([+-]) (\d+)\) = (-?\d+)\./);
  if (!m) throw new Error(`Unexpected question text: ${prompt}`);
  const a = Number(m[1]);
  const b = (m[2] === "+" ? 1 : -1) * Number(m[3]);
  const c = Number(m[4]);
  return { a, b, c, x: c / a - b };
}

const sign = (n: number) => (n >= 0 ? `+ ${n}` : `- ${-n}`);

/** Both routes from the brief, derived from the question's own numbers. */
export function routes({ a, b, c, x }: { a: number; b: number; c: number; x: number }) {
  return {
    divideFirst: [`x ${sign(b)} = ${c / a}`, `x = ${x}`],
    expandFirst: [`${a}x ${sign(a * b)} = ${c}`, `${a}x = ${c - a * b}`, `x = ${x}`],
  };
}

export async function enterLine(page: Page, line: string, nth: number) {
  await page.getByLabel(`Line ${nth}`).fill(line);
  await page.getByRole("button", { name: "Check this line" }).click();
  await expect(page.getByRole("list", { name: "Your lines" }).locator("li")).toHaveCount(nth + 1);
}
