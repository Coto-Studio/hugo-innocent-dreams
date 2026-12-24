import { afterAll, afterEach, beforeAll, describe, expect, test } from "bun:test";
import contact from "../data/en/contactinfo.yaml";
import connection from "../data/forms/connection.yaml";
import dartmouth from "../data/forms/dartmouth.yaml";
import manuscript from "../data/forms/manuscript.yaml";
import rewrite from "../data/forms/rewrite.yaml";
import storyThankYou from "../data/forms/story-thank-you.yaml";
import storyWelcome from "../data/forms/story-welcome.yaml";
import { BROWSER_START_TIMEOUT, openBrowserSite, openFromMenu, PHONE, PUZZLE } from "./browser-site.js";

const SUCCESS = "All set. Thank you!";
const FAILURE = "Something went wrong. Please try again.";
const READER = { name: "Test Reader", email: "reader@example.com" };

let browserSite;
let visit;

beforeAll(async () => {
  browserSite = await openBrowserSite();
}, BROWSER_START_TIMEOUT);

afterEach(() => visit?.close());
afterAll(() => browserSite?.close());

async function fillNewsletter(form) {
  await form.locator("[name=name]").fill(READER.name);
  await form.locator("[name=email]").fill(READER.email);
}

const submit = (form) => form.locator("button[type=submit]").click();
const message = (form, text, options) =>
  form.locator(".message.visible", { hasText: text }).waitFor(options);

describe("newsletter form", () => {
  test("puts the cursor in the field when its label is clicked", async () => {
    visit = await browserSite.open("/");
    const form = visit.page.locator("#subscribe form");
    await form.locator("label", { hasText: "Name" }).click();
    expect(await form.locator("[name=name]").evaluate((input) => input === document.activeElement)).toBe(true);
  });

  test("does not send when the required fields are empty", async () => {
    visit = await browserSite.open("/");
    const form = visit.page.locator("#subscribe form");
    await submit(form);
    expect(await form.locator(":invalid").count()).toBe(2);
    expect(await form.locator("[name=name]").evaluate((input) => input === document.activeElement)).toBe(true);
    expect(visit.submissions).toEqual([]);
  });

  test("sends the reader's details with a solved puzzle, then clears", async () => {
    visit = await browserSite.open("/");
    const form = visit.page.locator("#subscribe form");
    await fillNewsletter(form);
    await submit(form);
    await message(form, SUCCESS);

    expect(visit.submissions).toHaveLength(1);
    const [{ url, fields }] = visit.submissions;
    const { _botpoison, ...details } = fields;
    expect(url).toBe(contact.contactformaction);
    expect(details).toEqual({ ...READER, page: "/", component: "footer-form", website: "" });
    expect(JSON.parse(atob(_botpoison)).challenge).toEqual(PUZZLE);
    expect(await form.locator("[name=email]").inputValue()).toBe("");
  });

  test("reports a failure and keeps what the reader typed", async () => {
    visit = await browserSite.open("/", { formStatus: 500 });
    const form = visit.page.locator("#subscribe form");
    await fillNewsletter(form);
    await submit(form);
    await message(form, FAILURE);
    expect(await form.locator("[name=email]").inputValue()).toBe(READER.email);
  });

  async function sendFromModal() {
    const form = visit.page.locator("#subscribe-modal-form");
    await fillNewsletter(form);
    await submit(form);
    await message(form, SUCCESS, { timeout: 1000 });
    expect(visit.submissions).toHaveLength(1);
    expect(visit.submissions[0].url).toBe(contact.contactformaction);
    expect(visit.submissions[0].fields).toMatchObject({ ...READER, component: "subscribe-modal" });
  }

  test("sends from the subscribe modal", async () => {
    visit = await browserSite.open("/");
    await visit.page.locator(".subscribe-trigger").dispatchEvent("click");
    await sendFromModal();
  });

  test("sends on the first tap when the modal was opened from the phone menu", async () => {
    visit = await browserSite.open("/", { viewport: PHONE });
    await openFromMenu(visit.page, "subscribe");
    await sendFromModal();
  });
});

describe.each([
  ["connection", "/spread-the-word/", connection],
  ["dartmouth", "/feedback/dartmouth/", dartmouth],
  ["manuscript", "/feedback/manuscript/", manuscript],
  ["rewrite", "/feedback/rewrite/", rewrite],
  ["story-thank-you", "/workshop/tell-a-story/thank-you/", storyThankYou],
  ["story-welcome", "/workshop/tell-a-story/welcome/", storyWelcome],
])("%s form", (_, path, { formID, fields }) => {
  test("sends every written answer to its own form ID", async () => {
    visit = await browserSite.open(path);
    const form = visit.page.locator(`form[action="https://submit-form.com/${formID}"]`);
    const written = fields.filter(({ type }) => type === "text" || type === "textarea");
    const answers = Object.fromEntries(written.map(({ id }) => [id, `Answer to ${id}`]));
    for (const [id, text] of Object.entries(answers)) await form.locator(`[id="${id}"]`).fill(text);
    await submit(form);
    await message(form, SUCCESS);
    expect(visit.submissions).toHaveLength(1);
    expect(visit.submissions[0].url).toBe(`https://submit-form.com/${formID}`);
    expect(visit.submissions[0].fields).toMatchObject(answers);
  });
});
