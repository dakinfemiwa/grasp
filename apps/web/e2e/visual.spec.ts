import { expect, type Page, test } from "@playwright/test";

import { signIn, TEST_USER } from "./helpers";

/**
 * Compares the main pages with stored screenshots at the four widths in DESIGN_SYSTEM.md.
 * The API's answers are fixed here so that random questions and dates never change a picture; the app
 * itself never uses these values. Screenshots are stored per operating system. After an intended
 * change, or on a new system: npm run test:e2e -- visual --update-snapshots, then look at every image.
 */

const topic = (
  slug: string, title: string, description: string, levels: string[], questions = 0, confidence: string | null = "not_enough",
) => ({
  slug, title, description, levels, questions, confidence,
  kind: "model", sources: ["AL-DIFFERENTIATE"], last_at: questions ? "2026-12-23T12:00:00Z" : null,
});

const OVERVIEW = {
  adaptive_enabled: true,
  level_focus: "all",
  recent: ["differentiation", "quadratic-models"],
  topics: [
    topic("percentages", "Percentages", "Percentage changes and working back to the original.", ["gcse"]),
    topic("linear-models", "Linear models", "Turn a situation into a straight-line model, use it and say what it means.", ["gcse", "a_level"]),
    topic("quadratic-models", "Quadratic models", "Build a quadratic from a situation, solve it and reject answers that make no sense.", ["gcse_higher", "a_level"], 1),
    topic("differentiation", "Differentiation", "Differentiate polynomials and find gradients.", ["a_level"], 12, "developing"),
    topic("not-in-any-domain", "A topic without a domain", "Still listed, at the end.", ["a_level"]),
  ],
};
const OBJECTIVES = [
  { id: "CAL-01", title: "Differentiate a polynomial" },
  { id: "CAL-02", title: "Find the gradient of a curve" },
];
const field = (name: string, label: string, kind: string, help: string) => ({ name, label, kind, help, options: [], unit: null });
const INSTANCE = {
  id: 1, template_id: "AL-DIFFERENTIATE", template_version: 1, difficulty: 1,
  scenario: { id: "S", version: 1, title: "Differentiation", presentation: "text", review_status: "draft" },
  prompt: "A curve has equation y = x³ + 4x² + 4x. Find dy/dx and the gradient of the curve where x = 3.",
  figures: [],
  objectives: [{ id: "CAL-01", is_primary: true }, { id: "CAL-02", is_primary: false }],
  response_fields: [field("derivative", "dy/dx", "expression", "e.g. 6x^2 - 4x + 1"), field("gradient", "Gradient at the given point", "number", "")],
  hints: [{ id: "h", objective: "CAL-01", text: "Multiply by the power, then take one off the power." }],
};
const RESULT = {
  evidence_id: 1, attempt_number: 1, outcome: "partial", objective_outcomes: {}, expected_answer: {},
  steps: [
    { step: "a", objective: "CAL-01", outcome: "correct", feedback: "Correct." },
    { step: "b", objective: "CAL-02", outcome: "incorrect", feedback: "Substitute x = 3 into your derivative." },
  ],
  worked_solution: [
    { objective: "CAL-01", title: "Differentiate", text: "Differentiating term by term, dy/dx = 3x^2 + 8x + 4." },
    { objective: "CAL-02", title: "Find the gradient", text: "At x = 3, dy/dx = 55." },
  ],
};
const EVIDENCE = {
  note: "Counts of recorded evidence per objective. This is not an estimate of mastery.", total_attempts: 12, recent: [],
  objectives: OBJECTIVES.map((o, i) => ({ ...o, correct: 8 - i, incorrect: i * 2, missing: 1, last_outcome: i ? "incorrect" : "correct", last_at: null })),
};
const KNOWLEDGE = {
  enabled: true, worth_checking: [], note: "Based only on the lines you have written here. It is not a grade or a measure of ability, and it can be wrong.",
  skills: [{ id: "a", title: "Expand a single bracket", status: "developing", evidence_count: 8 }],
};

async function fixApi(page: Page) {
  const answers: [string, unknown][] = [
    ["students/me/overview", OVERVIEW], ["students/me/knowledge", KNOWLEDGE], ["objectives", OBJECTIVES],
    ["practice/evidence/summary", EVIDENCE], ["practice/instances", INSTANCE], ["practice/instances/1/attempts", RESULT],
  ];
  for (const [path, json] of answers)
    await page.route(`**/api/v1/${path}`, (route) =>
      // The browser asks permission first when the API is on another port.
      route.request().method() === "OPTIONS" ? route.fallback() : route.fulfill({ json, headers: { "access-control-allow-origin": "*" } }),
    );
}

const SIZES = [
  { width: 360, height: 780, touch: true },
  { width: 768, height: 1024, touch: true },
  { width: 1024, height: 768, touch: true },
  { width: 1440, height: 900, touch: false },
];

for (const { width, height, touch } of SIZES) {
  test.describe(`at ${width}px`, () => {
    test.use({ viewport: { width, height }, hasTouch: touch, isMobile: touch });
    test.describe.configure({ timeout: 120_000 });

    async function matches(page: Page, name: string) {
      // The Next.js development button is not part of the app.
      await page.addStyleTag({ content: "nextjs-portal { display: none !important }" });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), "sideways scroll").toBeLessThanOrEqual(0);
      await expect(page).toHaveScreenshot(`${name}-${width}.png`, {
        fullPage: true,
        animations: "disabled",
        maxDiffPixelRatio: 0.01,
        // The account button and the username belong to whoever runs the tests.
        mask: [page.getByTestId("account"), page.getByRole("heading", { level: 1, name: /^(Hello|Your overview)/ })],
      });
    }

    test("terms", async ({ page }) => {
      await page.goto("/terms");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    });

    test("signed-in pages", async ({ page }) => {
      test.skip(!TEST_USER, "set E2E_CLERK_USER and E2E_CLERK_USER_PASSWORD to run the signed-in scenarios");
      await signIn(page);
      await fixApi(page);

      await page.goto("/");
      await expect(page.getByRole("heading", { name: "Recent topics" })).toBeVisible();
      await matches(page, "overview");

      await page.goto("/practice");
      await expect(page.getByRole("heading", { name: "Other topics" })).toBeVisible();
      await matches(page, "practice");

      await page.goto("/practice/differentiation");
      await page.getByRole("button", { name: "Start a question" }).click();
      await expect(page.getByRole("button", { name: "Check my answer" })).toBeVisible();
      await matches(page, "question");

      await page.getByLabel("dy/dx").fill("3x^2+8x+4");
      await page.getByLabel("Gradient at the given point").fill("50");
      await page.getByRole("button", { name: "Check my answer" }).click();
      await expect(page.getByRole("heading", { name: "Feedback" })).toBeFocused();
      await matches(page, "feedback");

      await page.goto("/progress");
      await expect(page.getByRole("heading", { name: "Skills" })).toBeVisible();
      await expect(page.getByText("Expand a single bracket")).toBeVisible();
      await matches(page, "progress");
    });
  });
}
