import { afterAll, afterEach, beforeAll, expect, test } from "bun:test";
import { BROWSER_START_TIMEOUT, openBrowserSite, PHONE } from "./browser-site.js";

let browserSite;
let visit;

beforeAll(async () => {
  browserSite = await openBrowserSite();
}, BROWSER_START_TIMEOUT);

afterEach(() => visit?.close());
afterAll(() => browserSite?.close());

const loaded = (picture) => picture.evaluate((img) => img.complete && img.naturalWidth > 0);

async function openPortrait(options) {
  visit = await browserSite.open("/", options);
  const { page } = visit;
  const trigger = page.locator(".enlarge");
  const enlarged = page.locator(".enlarged");
  await trigger.scrollIntoViewIfNeeded();
  await trigger.locator("img").evaluate((img) => img.decode());
  return { page, trigger, enlarged };
}

test.each([
  ["close button", (page) => page.locator(".enlarged-close").click()],
  ["backdrop", (page) => page.mouse.click(5, 5)],
  ["Escape key", (page) => page.keyboard.press("Escape")],
])("the portrait enlarges and closes with the %s", async (_control, dismiss) => {
  const { page, trigger, enlarged } = await openPortrait({ viewport: PHONE });
  expect(await enlarged.isVisible()).toBe(false);
  await trigger.click();
  await enlarged.waitFor({ state: "visible" });
  await dismiss(page);
  await enlarged.waitFor({ state: "hidden" });
});

test("the enlarged portrait works without scripts", async () => {
  visit = await browserSite.open("/", { javaScriptEnabled: false });
  await visit.page.locator(".enlarge").click();
  await visit.page.locator(".enlarged").waitFor({ state: "visible" });
});

test("the large picture is only downloaded when it is opened", async () => {
  const { trigger, enlarged } = await openPortrait();
  const large = enlarged.locator("img");
  expect(await loaded(large)).toBe(false);
  await trigger.click();
  await large.evaluate((img) => img.decode());
  expect(await loaded(large)).toBe(true);
});

test("closing the portrait from the keyboard returns to it", async () => {
  const { page, trigger, enlarged } = await openPortrait();
  await trigger.focus();
  await page.keyboard.press("Enter");
  await enlarged.waitFor({ state: "visible" });
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await enlarged.waitFor({ state: "hidden" });
  expect(await trigger.evaluate((button) => button === document.activeElement)).toBe(true);
});
