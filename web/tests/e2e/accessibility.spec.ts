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

// Reduced motion drops the loop, the damping and the drift — not the picture.
// A still landscape is not motion, so the canvas stays and the participant
// index comes on screen instead of waiting behind a Tab press.
test("reduced-motion visitors get a still field and a visible index", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.waitForTimeout(1500);

  await expect(page.locator("canvas")).toHaveCount(1);

  const index = page.getByRole("navigation", { name: /All 265 participants/ });
  await expect(index).toBeVisible();
  await expect(index.getByRole("link")).toHaveCount(265);

  // Nothing may be animating: two samples a beat apart must be identical.
  const first = await page.locator("canvas").screenshot();
  await page.waitForTimeout(600);
  const second = await page.locator("canvas").screenshot();
  expect(Buffer.compare(first, second)).toBe(0);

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

test("the field fills the viewport and carries one visible link", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  await page.waitForTimeout(1500);

  const canvas = page.locator(".field canvas");
  await expect(canvas).toBeVisible();

  // Edge to edge. A canvas that drifts off its frame was the regression that
  // motivated this check in the first place; now the frame is the viewport.
  const box = await canvas.boundingBox();
  const viewport = page.viewportSize();
  expect(box).not.toBeNull();
  expect(Math.abs((box?.width ?? 0) - (viewport?.width ?? 0))).toBeLessThan(3);
  expect(Math.abs((box?.height ?? 0) - (viewport?.height ?? 0))).toBeLessThan(3);

  // The archive panel is the only chrome the field is allowed: no header, no
  // footer, no filter toggles, no stats bar.
  await expect(page.locator("header")).toHaveCount(0);
  await expect(page.locator("footer")).toHaveCount(0);
  await expect(page.getByRole("button")).toHaveCount(0);

  const chrome = page.getByRole("navigation", { name: "The archive" });
  await expect(chrome.getByRole("link", { name: "About" })).toHaveAttribute(
    "href",
    "/about/",
  );
  await expect(chrome.getByRole("link", { name: "The model" })).toHaveAttribute(
    "href",
    "/the-model/",
  );
  await expect(
    chrome.getByRole("link", { name: "The uncertain" }),
  ).toHaveAttribute("href", "/uncertain/");
  await expect(chrome.getByRole("link", { name: "A stranger" })).toHaveAttribute(
    "href",
    "/random/",
  );
  await expect(
    chrome.getByRole("link", { name: "hello@aadrikas.space" }),
  ).toHaveAttribute("href", "mailto:hello@aadrikas.space");

  await expectNoSeriousAxeViolations(page);
});

// The whole point of the panel: it belongs to the camera, not to the corner.
test("the archive panel resolves as the camera pulls back", async ({ page }) => {
  // Two WebGL scenes rendering under software GL on the same machine, so the
  // damping settles slower here than it does in isolation.
  test.setTimeout(60_000);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");

  const chrome = page.locator(".field-chrome");
  const opacity = () =>
    chrome.evaluate((node) => Number(getComputedStyle(node).opacity));

  // Faint but present on arrival, so there is always a visible way out.
  await expect.poll(opacity, { timeout: 15_000 }).toBeGreaterThan(0.15);
  const onLoad = await opacity();
  expect(onLoad).toBeLessThan(0.8);

  // Centre of whatever viewport this project uses — a hardcoded point lands
  // outside the frame on the phone and the wheel never reaches the canvas.
  const size = page.viewportSize()!;
  await page.mouse.move(size.width / 2, size.height / 2);
  for (let i = 0; i < 20; i += 1) await page.mouse.wheel(0, 240);
  await expect.poll(opacity, { timeout: 15_000 }).toBeGreaterThan(0.9);

  for (let i = 0; i < 40; i += 1) await page.mouse.wheel(0, -240);
  await expect.poll(opacity, { timeout: 15_000 }).toBeLessThan(0.05);

  // Even fully dissolved it stays on the keyboard path out of the field.
  await chrome.getByRole("link", { name: "About" }).focus();
  await expect.poll(opacity, { timeout: 5_000 }).toBeGreaterThan(0.9);
});

test("the field neither scrolls nor grows a second screen", async ({ page }) => {
  await page.goto("/");
  await page.waitForTimeout(1200);
  const overflow = await page.evaluate(() => ({
    x: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    y: document.documentElement.scrollHeight - document.documentElement.clientHeight,
  }));
  expect(overflow).toEqual({ x: 0, y: 0 });
});

test("hovering a participant reads them out, and clicking opens the letter", async ({
  page,
}) => {
  test.setTimeout(60_000);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  await expect(page.locator(".field canvas")).toBeVisible();
  await page.waitForTimeout(1500);

  const size = page.viewportSize()!;
  const readout = page.locator(".field__read");

  // Participants are meant to be hard to find by eye, so sweep a lattice until
  // one resolves. A sweep that finds nobody is a hit-testing failure. Kept
  // coarse deliberately: every probe is a round trip, and with a 22px hit
  // radius around 265 marks a hit lands within the first handful.
  let hit: { x: number; y: number } | null = null;
  for (let row = 2; row < 14 && !hit; row += 1) {
    for (let column = 2; column < 18; column += 1) {
      const x = (size.width * column) / 19;
      const y = (size.height * row) / 15;
      await page.mouse.move(x, y);
      if (await readout.count()) {
        hit = { x, y };
        break;
      }
    }
  }
  expect(hit, "no participant was hoverable anywhere in the frame").not.toBeNull();

  // Minimal, and made of real fields: id, emotion, confidence, cohort.
  await expect(readout).toContainText(/confidence \d\.\d{3}/i);

  // It must leave the moment the pointer does.
  await page.mouse.move(2, 2);
  await expect(readout).toHaveCount(0);

  await page.mouse.move(hit!.x, hit!.y);
  await page.mouse.click(hit!.x, hit!.y);
  await expect(page).toHaveURL(
    /\/(counters|imaginers|listeners|lonely)\/[^/]+\/?$/,
  );
  await expect(page.getByRole("region", { name: "Letter" })).toBeVisible();

  // And back returns to the field, not to a blank page.
  await page.goBack();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.locator(".field canvas")).toBeVisible();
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

// Long index pages are easy to let run past the frame on a phone.
for (const route of ["/uncertain/", "/counters/"]) {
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
  test(`${route} discloses that a machine wrote it and a human read it`, async ({
    page,
  }) => {
    await page.goto(route);

    await expect(
      page.getByText(/Generated AI draft, read and approved by a human/),
    ).toBeVisible();
    await expect(page.getByText(/not participant testimony/).first()).toBeVisible();

    // "unreviewed" was true of every page until a human read all 265. It is
    // now false, so it must not survive anywhere.
    await expect(page.getByText(/unreviewed/i)).toHaveCount(0);

    const disclosure = page.getByRole("region", { name: "Draft disclosure" });
    await expect(
      disclosure.getByRole("link", { name: "hello@aadrikas.space" }),
    ).toHaveAttribute("href", "mailto:hello@aadrikas.space");
    await expect(page.getByText(/No generated draft is available/)).toHaveCount(
      0,
    );
    await expectNoSeriousAxeViolations(page);
  });
}

// The 22 drafts carrying an automated finding are reviewed but not cleared.
// A page must never assert both states.
test("a flagged draft is reviewed without claiming to be cleared", async ({
  page,
}) => {
  await page.goto("/lonely/sub-42/");
  await expect(page.getByText("Held for editorial repair")).toBeVisible();
  await expect(
    page.getByText(/not cleared for publication as written/),
  ).toBeVisible();
});

test("a clean draft claims clearance without claiming testimony", async ({
  page,
}) => {
  await page.goto("/counters/Subject00/");
  await expect(page.getByText("Held for editorial repair")).toHaveCount(0);
  await expect(
    page.getByText(/not cleared for publication as written/),
  ).toHaveCount(0);
  await expect(page.getByText(/not participant testimony/).first()).toBeVisible();
});
