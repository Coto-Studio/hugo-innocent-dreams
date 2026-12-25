import { afterAll, afterEach, beforeAll, expect, test } from "bun:test";
import { BROWSER_START_TIMEOUT, openBrowserSite, PHONE } from "./browser-site.js";

const PAGE = "/early-reader/";

let browserSite;
let visit;

beforeAll(async () => {
  browserSite = await openBrowserSite();
}, BROWSER_START_TIMEOUT);

afterEach(() => visit?.close());
afterAll(() => browserSite?.close());

const shift = (page) =>
  page.locator("#wrapper > .bg").evaluate((bg) => new DOMMatrix(getComputedStyle(bg).transform).f);

async function scrollTo(page, top) {
  await page.evaluate((y) => window.scrollTo(0, y), top);
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => setTimeout(done))));
}

test("the background moves more slowly than the page on a wide screen", async () => {
  visit = await browserSite.open(PAGE);
  await scrollTo(visit.page, 400);
  expect(await shift(visit.page)).toBeCloseTo(400 * 0.925, 0);
  await scrollTo(visit.page, 0);
  expect(await shift(visit.page)).toBe(0);
});

test("the background stays still on a phone", async () => {
  visit = await browserSite.open(PAGE, { viewport: PHONE });
  await scrollTo(visit.page, 400);
  expect(await visit.page.locator("#wrapper > .bg.fixed").count()).toBe(1);
  expect(await shift(visit.page)).toBe(0);
});

test("the homepage has the dream instead of a moving background", async () => {
  visit = await browserSite.open("/");
  expect(await visit.page.locator("#wrapper > .bg").count()).toBe(0);
});
