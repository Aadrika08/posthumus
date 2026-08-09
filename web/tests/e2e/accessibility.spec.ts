import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const REPRESENTATIVE_ROUTES = [
  "/counters/Subject00/",
  "/imaginers/S001/",
  "/listeners/sub-01/",
  "/lonely/sub-01/",
] as const;

// Index pages that carry the argument but had no axe coverage before.
const INDEX_ROUTES = [
  "/uncertain/",
  "/emotions/joy/",
  "/counters/",
  "/the-model/",
] as const;

async function expectNoSeriousAxeViolations(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const serious = results.violations.filter(
    (violation) =>
      violation.impact === "serious" || violation.impact === "critical",
  );
  expect(serious, JSON.stringify(serious, null, 2)).toEqual([]);
}

test("reduced-motion visitors get a static keyboard navigator", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");

  await expect(page.getByText("Motion is reduced.")).toBeVisible();
  await expect(
    page.getByText(/Browse all 265 participants by keyboard/).first(),
  ).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
  await expectNoSeriousAxeViolations(page);
});

test("about page exposes the takedown contact", async ({ page }) => {
  await page.goto("/about/");

  const contact = page
    .getByRole("link", { name: "hello@aadrikas.space" })
    .first();
  await expect(contact).toHaveAttribute("href", "mailto:hello@aadrikas.space");
  await expectNoSeriousAxeViolations(page);
});

test("the field fills its frame and filters the live population", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");

  const frame = page.locator(".field");
  const canvas = frame.locator("canvas");
  await expect(canvas).toBeVisible();

  // The canvas must track the frame exactly; a drifting canvas was the
  // regression that motivated this check in the first place.
  const [frameBox, canvasBox] = await Promise.all([
    frame.boundingBox(),
    canvas.boundingBox(),
  ]);
  expect(frameBox).not.toBeNull();
  expect(canvasBox).not.toBeNull();
  expect(Math.abs((frameBox?.width ?? 0) - (canvasBox?.width ?? 0))).toBeLessThan(
    3,
  );
  expect(
    Math.abs((frameBox?.height ?? 0) - (canvasBox?.height ?? 0)),
  ).toBeLessThan(3);

  await page.getByRole("button", { name: "counters", exact: true }).click();
  await expect(frame.getByText(/36 marks/i)).toBeVisible();

  // 245 of 265 sit below the threshold, so the filter is nearly the whole
  // corpus. If that ever stops being true the copy has to change with it.
  await page.getByRole("button", { name: "All", exact: true }).click();
  await page.getByRole("button", { name: "Under 0.35" }).click();
  await expect(frame.getByText(/245 marks/i)).toBeVisible();

  await page.getByRole("button", { name: "Under 0.35" }).click();
  await expect(frame.getByText(/265 marks/i)).toBeVisible();
  await expectNoSeriousAxeViolations(page);
});

test("the field opens a letter when a mark is clicked", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");

  // Narrow to the smallest cohort, then sweep a coarse lattice until a click
  // lands on a mark. Marks sit on a phyllotaxis spiral, so no single point is
  // guaranteed to be over one — but 21 of them in a fitted frame means the
  // sweep finds one quickly, and a miss is a genuine hit-testing failure.
  await page.getByRole("button", { name: "listeners", exact: true }).click();
  const box = await page.locator(".field canvas").boundingBox();
  expect(box).not.toBeNull();

  const STEPS = 12;
  for (let row = 1; row < STEPS && page.url().endsWith("/"); row += 1) {
    for (let column = 1; column < STEPS; column += 1) {
      await page.mouse.click(
        (box?.x ?? 0) + ((box?.width ?? 0) * column) / STEPS,
        (box?.y ?? 0) + ((box?.height ?? 0) * row) / STEPS,
      );
      if (!page.url().endsWith("/")) break;
    }
  }

  await expect(page).toHaveURL(/\/listeners\/[^/]+\/?$/);
  await expect(page.getByRole("region", { name: "Letter" })).toBeVisible();
});

test("mobile letter layout has no horizontal overflow", async ({ page }) => {
  await page.goto("/counters/Subject00/");
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
  }));
  expect(dimensions.document).toBe(dimensions.viewport);
  await expect(page.getByRole("region", { name: "Letter" })).toBeVisible();
});

// The field carries overlaid chrome that is easy to let run past the frame,
// so the home page needs its own overflow guard, not just the letter page.
for (const route of ["/", "/uncertain/", "/counters/"]) {
  test(`${route} does not scroll sideways`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(route);
    await page.waitForTimeout(500);
    const overflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
    );
    expect(overflow).toBe(0);
  });
}

test("a participant with no kin says so instead of rendering blank", async ({
  page,
}) => {
  await page.goto("/lonely/sub-37/");
  const kin = page.getByRole("region", { name: "Nearest kin" });
  await expect(kin).toBeVisible();
  await expect(kin.getByText(/No other participant came within/)).toBeVisible();
});

test("a draft held for repair carries its warning", async ({ page }) => {
  await page.goto("/lonely/sub-42/");
  await expect(page.getByText("Held for editorial repair")).toBeVisible();
});

for (const route of INDEX_ROUTES) {
  test(`${route} is accessible`, async ({ page }) => {
    await page.goto(route);
    await expectNoSeriousAxeViolations(page);
  });
}

for (const route of REPRESENTATIVE_ROUTES) {
  test(`${route} discloses generated and unreviewed status`, async ({
    page,
  }) => {
    await page.goto(route);

    await expect(
      page.getByText("Private preview — generated, unreviewed AI draft."),
    ).toBeVisible();
    await expect(page.getByText(/not participant testimony/).first()).toBeVisible();
    const disclosure = page.getByRole("region", {
      name: "Private preview disclosure",
    });
    await expect(
      disclosure.getByRole("link", { name: "hello@aadrikas.space" }),
    ).toHaveAttribute("href", "mailto:hello@aadrikas.space");
    await expect(page.getByText(/No generated draft is available/)).toHaveCount(
      0,
    );
    await expectNoSeriousAxeViolations(page);
  });
}
