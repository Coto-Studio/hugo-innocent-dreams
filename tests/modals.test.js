import { afterAll, afterEach, beforeAll, describe, expect, test } from "bun:test";
import params from "../config/_default/params.toml";
import { BROWSER_START_TIMEOUT, openBrowserSite, openFromMenu, PHONE } from "./browser-site.js";

let browserSite;
let visit;

beforeAll(async () => {
  browserSite = await openBrowserSite();
}, BROWSER_START_TIMEOUT);

afterEach(() => visit?.close());
afterAll(() => browserSite?.close());

const clickBackdrop = (page) => page.mouse.click(5, 5);
const clickInside = (selector) => (page) => page.locator(`dialog[open] ${selector}`).click();
const pressEscape = (page) => page.keyboard.press("Escape");

describe.each([
  ["subscribe", "close button", clickInside(".close-modal-x")],
  ["subscribe", "cancel button", clickInside(".close-modal")],
  ["subscribe", "backdrop", clickBackdrop],
  ["subscribe", "Escape key", pressEscape],
  ["share", "close button", clickInside(".close-modal-x")],
  ["share", "backdrop", clickBackdrop],
  ["share", "Escape key", pressEscape],
])("%s modal", (name, control, dismiss) => {
  test(`opens from the phone menu and closes with the ${control}`, async () => {
    visit = await browserSite.open("/", { viewport: PHONE });
    const modal = visit.page.locator(`#${name}-modal`);
    expect(await modal.isVisible()).toBe(false);
    await openFromMenu(visit.page, name);
    expect(await modal.isVisible()).toBe(true);
    await dismiss(visit.page);
    expect(await modal.isVisible()).toBe(false);
  });
});

test.each(["subscribe", "share"])("opening the %s modal closes the phone menu", async (name) => {
  visit = await browserSite.open("/", { viewport: PHONE });
  await openFromMenu(visit.page, name);
  expect(await visit.page.locator("body.is-navPanel-visible").count()).toBe(0);
});

test("share modal copies the share link", async () => {
  visit = await browserSite.open("/", { viewport: PHONE });
  await openFromMenu(visit.page, "share");
  await visit.page.locator(".copy-url-btn").click();
  await visit.page.locator(".copy-url-btn.copied").waitFor();
  expect(await visit.page.evaluate(() => navigator.clipboard.readText())).toBe(params.shareURL);
});
