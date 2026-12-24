import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import dev from "../config/dev/config.toml";
import main from "../config/main/config.toml";
import baseline from "./site-baseline.json";
import { brokenLinks, buildSite, duplicateIds, readPages } from "./built-site.js";

describe.each([
  ["main", main.baseURL],
  ["dev", dev.baseURL],
])("%s site", (environment, baseURL) => {
  let site;
  let pages;

  beforeAll(async () => {
    site = await buildSite(environment);
    pages = await readPages(site.root);
  });

  afterAll(() => site?.remove());

  test("builds without new Hugo warnings", () => {
    expect(site.warnings.filter((warning) => !baseline.warnings.includes(warning))).toEqual([]);
  });

  test("has no new broken internal links", () => {
    const broken = brokenLinks(site.root, baseURL, pages);
    expect(broken.filter((link) => !baseline.brokenLinks.includes(link))).toEqual([]);
  });

  test("uses each ID once per page", () => {
    expect(duplicateIds(pages)).toEqual([]);
  });
});
