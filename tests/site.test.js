import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import dev from "../config/dev/config.toml";
import main from "../config/main/config.toml";
import baseline from "./site-baseline.json";
import { brokenLinks, buildSite } from "./built-site.js";

describe.each([
  ["main", main.baseURL],
  ["dev", dev.baseURL],
])("%s site", (environment, baseURL) => {
  let site;

  beforeAll(async () => {
    site = await buildSite(environment);
  });

  afterAll(() => site?.remove());

  test("builds without new Hugo warnings", () => {
    expect(site.warnings.filter((warning) => !baseline.warnings.includes(warning))).toEqual([]);
  });

  test("has no new broken internal links", async () => {
    const broken = await brokenLinks(site.root, baseURL);
    expect(broken.filter((link) => !baseline.brokenLinks.includes(link))).toEqual([]);
  });
});
