import { join } from "node:path";
import { chromium } from "playwright-core";
import main from "../config/main/config.toml";
import { buildSite, publishedFile } from "./built-site.js";

const SITE_ORIGIN = new URL(main.baseURL).origin;
const FORM_ORIGIN = "https://submit-form.com";
const PUZZLE_ORIGIN = "https://api.botpoison.com";
const ACTION_TIMEOUT = 10_000;
export const DESKTOP = { width: 1440, height: 900 };
export const PHONE = { width: 375, height: 812 };
const DRAWS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"];
const NEVER_DRAWS = ["--disable-3d-apis"];

export const BROWSER_START_TIMEOUT = 60_000;

export const PUZZLE = { payload: { nonce: "test-nonce", difficulty: 1, hardness: 1 } };

function answer(route, status, json) {
  return route.fulfill({ status, json, headers: { "access-control-allow-origin": "*" } });
}

function serveFile(route, root, pathname) {
  const file = publishedFile(root, pathname);
  return file ? route.fulfill({ path: join(root, file) }) : route.fulfill({ status: 404 });
}

export async function openFromMenu(page, name) {
  await page.locator("#navPanelToggle").click();
  await page.locator(`#navPanel .${name}-trigger`).click();
}

function acceptSoftwareDrawing() {
  const { getContext } = HTMLCanvasElement.prototype;
  HTMLCanvasElement.prototype.getContext = function (type, options) {
    return getContext.call(this, type, { ...options, failIfMajorPerformanceCaveat: false });
  };
}

export async function openBrowserSite({ draws = false } = {}) {
  const site = await buildSite("main");
  const browser = await chromium.launch({ channel: "chrome", args: draws ? DRAWS : NEVER_DRAWS });

  async function open(path, { formStatus = 200, viewport = DESKTOP, missing, ...options } = {}) {
    const context = await browser.newContext({
      viewport,
      ...options,
      permissions: ["clipboard-read", "clipboard-write"],
    });
    if (draws) await context.addInitScript(acceptSoftwareDrawing);
    const submissions = [];
    await context.route("**/*", (route) => {
      const request = route.request();
      const { origin, pathname } = new URL(request.url());
      if (missing && pathname.includes(missing)) return route.fulfill({ status: 404 });
      if (origin === SITE_ORIGIN) return serveFile(route, site.root, pathname);
      if (origin === PUZZLE_ORIGIN) return answer(route, 200, PUZZLE);
      if (origin !== FORM_ORIGIN) return route.abort();
      submissions.push({ url: request.url(), fields: request.postDataJSON() });
      return answer(route, formStatus, {});
    });
    const page = await context.newPage();
    page.setDefaultTimeout(ACTION_TIMEOUT);
    await page.goto(new URL(path, SITE_ORIGIN).href);
    return { page, submissions, close: () => context.close() };
  }

  async function close() {
    await browser.close();
    await site.remove();
  }

  return { open, close };
}
