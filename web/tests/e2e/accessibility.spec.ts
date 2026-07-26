import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const REPRESENTATIVE_ROUTES = [
  "/counters/Subject00/",
  "/imaginers/S001/",
  "/listeners/sub-01/",
  "/lonely/sub-01/",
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
    page.getByText(/Browse all 265 participants by keyboard/),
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

test("constellation fits its frame and filters the live graph", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");

  const frame = page.locator(".graph-frame");
  const canvas = frame.locator("canvas");
  await expect(canvas).toBeVisible();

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

  await page.getByRole("button", { name: "Counters" }).click();
  await expect(frame.getByText(/36 lights/i)).toBeVisible();
  await page.getByRole("button", { name: "All" }).click();
  await expect(frame.getByText(/265 lights/i)).toBeVisible();
  await expectNoSeriousAxeViolations(page);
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

for (const route of REPRESENTATIVE_ROUTES) {
  test(`${route} discloses generated and unreviewed status`, async ({
    page,
  }) => {
    await page.goto(route);

    await expect(
      page.getByText("Private preview — generated, unreviewed AI draft."),
    ).toBeVisible();
    await expect(page.getByText(/not participant testimony/)).toBeVisible();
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
