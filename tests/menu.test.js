import { afterAll, afterEach, beforeAll, expect, test } from "bun:test";
import { BROWSER_START_TIMEOUT, DESKTOP, openBrowserSite, PHONE } from "./browser-site.js";

const PAGE = "/early-reader/";

let browserSite;
let visit;

beforeAll(async () => {
  browserSite = await openBrowserSite();
}, BROWSER_START_TIMEOUT);

afterEach(() => visit?.close());
afterAll(() => browserSite?.close());

async function openPhone(path = PAGE) {
  visit = await browserSite.open(path, { viewport: PHONE, hasTouch: true });
  const { page } = visit;
  const menu = page.locator("#navPanel");
  const button = page.locator("#navPanelToggle");
  return { page, menu, button };
}

async function swipeRight(page) {
  const touch = await page.context().newCDPSession(page);
  const send = (type, touchPoints) => touch.send("Input.dispatchTouchEvent", { type, touchPoints });
  await send("touchStart", [{ x: 150, y: 500 }]);
  await send("touchMove", [{ x: 200, y: 500 }]);
  await send("touchMove", [{ x: 300, y: 500 }]);
  await send("touchEnd", []);
}

test.each([
  ["close button", (page) => page.locator("#navPanel .close").click()],
  ["page behind it", (page) => page.mouse.click(20, 400)],
  ["tap on the page behind it", (page) => page.touchscreen.tap(20, 400)],
  ["swipe to the right", swipeRight],
])("the phone menu opens and closes with the %s", async (_control, dismiss) => {
  const { page, menu, button } = await openPhone();
  expect(await menu.isVisible()).toBe(false);
  await button.click();
  await menu.waitFor({ state: "visible" });
  await dismiss(page);
  await menu.waitFor({ state: "hidden" });
  expect(new URL(page.url()).pathname).toBe(PAGE);
});

test("a link in the phone menu opens its page", async () => {
  const { page, menu, button } = await openPhone();
  await button.click();
  const link = menu.locator(".links a[href$='/news/']");
  await link.click();
  await page.waitForURL("**/news/");
});

test.each(["/", PAGE])("the Menu button on %s gets a background past the top", async (path) => {
  const { page, button } = await openPhone(path);
  const plain = page.locator("#navPanelToggle:not(.alt)");
  const filled = page.locator("#navPanelToggle.alt");
  await plain.waitFor();
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await filled.waitFor();
  await page.evaluate(() => window.scrollTo(0, 0));
  await plain.waitFor();
  expect(await button.isVisible()).toBe(true);
});

test("the links move between the page and the phone menu with the window's width", async () => {
  visit = await browserSite.open(PAGE, { viewport: DESKTOP });
  const { page } = visit;
  const inPage = page.locator("#nav .links");
  const inMenu = page.locator("#navPanel .links");
  expect(await inPage.isVisible()).toBe(true);
  await page.setViewportSize(PHONE);
  await inMenu.waitFor({ state: "attached" });
  expect(await inPage.count()).toBe(0);
  await page.setViewportSize(DESKTOP);
  await inPage.waitFor({ state: "visible" });
  expect(await inMenu.count()).toBe(0);
});
