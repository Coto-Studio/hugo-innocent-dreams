import { afterAll, afterEach, beforeAll, describe, expect, test } from "bun:test";
import { SCENES } from "../assets/js/dream/story.js";
import { BROWSER_START_TIMEOUT, openBrowserSite, PHONE } from "./browser-site.js";

const SMALL = { width: 320, height: 420 };
const BLANK_SCREENSHOT = 10_000;
const WHOLE_TOUR = 20_000;
const DRAWING_TIMEOUT = 90_000;

let browserSite;
let visit;

afterEach(() => visit?.close());

const openSite = (options) => async () => {
  browserSite = await openBrowserSite(options);
};
const closeSite = () => browserSite?.close();

const screenOf = (page) =>
  page.evaluate(() => {
    const box = (selector) => document.querySelector(selector).getBoundingClientRect().toJSON();
    return {
      width: innerWidth,
      height: innerHeight,
      scrollWidth: document.documentElement.scrollWidth,
      dream: box("#dream"),
      page: box("#wrapper"),
      words: box("#dream .words"),
      arrow: box("#dream .arrow"),
    };
  });

describe("dream without WebGL", () => {
  beforeAll(openSite(), BROWSER_START_TIMEOUT);
  afterAll(closeSite);

  test.each([
    [1920, 1080],
    [1180, 820],
    [820, 1180],
    [768, 1024],
    [844, 390],
    [390, 844],
    [320, 568],
  ])("fits a %d by %d screen, with the page right below it", async (width, height) => {
    visit = await browserSite.open("/", { viewport: { width, height } });
    await visit.page.locator("#dream:not(.is-awake)").waitFor();
    expect(await visit.page.locator("#dream .words").isVisible()).toBe(true);
    const screen = await screenOf(visit.page);
    expect(screen.scrollWidth).toBe(width);
    expect(screen.dream.height).toBe(height);
    expect(screen.page.top).toBe(height);
    expect(screen.words.left).toBeGreaterThanOrEqual(0);
    expect(screen.words.right).toBeLessThanOrEqual(width);
    expect(screen.arrow.top).toBeGreaterThan(screen.words.bottom);
    expect(screen.arrow.bottom).toBeLessThanOrEqual(height);
  });

  test("keeps a space between the subtitle's lines when they run together on a phone", async () => {
    visit = await browserSite.open("/", { viewport: PHONE });
    const lines = await visit.page.locator("#dream p span").allTextContents();
    expect(lines.length).toBeGreaterThan(1);
    expect(await visit.page.locator("#dream p").innerText()).toBe(lines.join(" "));
  });

  test("shows the title and the page when scripts are off", async () => {
    visit = await browserSite.open("/", { javaScriptEnabled: false });
    expect(await visit.page.locator("#dream h1").isVisible()).toBe(true);
    expect((await visit.page.locator("#wrapper").boundingBox()).y).toBe(900);
  });
});

describe("dream with WebGL", () => {
  beforeAll(openSite({ draws: true }), BROWSER_START_TIMEOUT);
  afterAll(closeSite);

  const scrollToScene = (screens) => visit.page.evaluate((s) => scrollTo(0, s * innerHeight), screens);
  const waitForPicture = async () => {
    while ((await visit.page.screenshot({ timeout: DRAWING_TIMEOUT })).length < BLANK_SCREENSHOT) await visit.page.waitForTimeout(200);
  };

  test("replaces the title with the picture as the reader scrolls", async () => {
    visit = await browserSite.open("/", { viewport: SMALL });
    await scrollToScene(SCENES.complete);
    await waitForPicture();
    expect(await visit.page.locator("#dream .words").evaluate((words) => words.style.opacity)).toBe("0");
    expect(await visit.page.locator("#dream .arrow").isVisible()).toBe(false);
  }, DRAWING_TIMEOUT);

  test("draws the picture again after the browser drops it", async () => {
    visit = await browserSite.open("/", { viewport: SMALL });
    await scrollToScene(SCENES.complete);
    await waitForPicture();
    await visit.page.evaluate(async () => {
      const canvas = document.querySelector("#dream canvas");
      const loss = canvas.getContext("webgl2").getExtension("WEBGL_lose_context");
      const lost = new Promise((resolve) => canvas.addEventListener("webglcontextlost", resolve));
      loss.loseContext();
      await lost;
      setTimeout(() => loss.restoreContext());
      await new Promise((resolve) => canvas.addEventListener("webglcontextrestored", resolve));
    });
    await waitForPicture();
  }, DRAWING_TIMEOUT);

  test("the arrow plays the story and ends on the page", async () => {
    visit = await browserSite.open("/", { viewport: SMALL });
    const { page } = visit;
    await page.clock.install();
    await page.reload();
    await page.locator("#dream .arrow[style]").click();
    await page.clock.fastForward(WHOLE_TOUR);
    await page.waitForFunction(() => document.activeElement.id === "wrapper");
    expect((await screenOf(page)).page.top).toBeCloseTo(0, 0);
  }, DRAWING_TIMEOUT);

  test("the arrow goes straight to the page when the reader prefers less motion", async () => {
    visit = await browserSite.open("/", { viewport: SMALL, reducedMotion: "reduce" });
    await visit.page.locator("#dream .arrow[style]").click();
    expect((await screenOf(visit.page)).page.top).toBeCloseTo(0, 0);
  }, DRAWING_TIMEOUT);

  test("falls back to the still picture when the strokes can't be loaded", async () => {
    visit = await browserSite.open("/", { viewport: SMALL, missing: "strokes" });
    await visit.page.locator("#dream:not(.is-awake)").waitFor();
    expect(await visit.page.locator("#dream .words").isVisible()).toBe(true);
    expect((await screenOf(visit.page)).page.top).toBe(SMALL.height);
  }, DRAWING_TIMEOUT);
});
