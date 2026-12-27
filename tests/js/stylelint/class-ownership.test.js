// @vitest-environment node
import { describe, expect, test } from "vitest";

import { lintProject } from "./helpers.js";

const RULES = { "jg/class-ownership": [true, { shared: ["active", "bi"] }] };

function lint(path, css) {
  const files = {
    "css/base/card.css": "",
    "css/components/logos.css": "",
    [`css/${path}`]: css,
  };
  return lintProject(files, `css/${path}`, RULES);
}

describe("jg/class-ownership", () => {
  test.each([
    ".logos-item.active .bi {}",
    ".logos > :first-child {}",
    "audio {}",
    "@keyframes logos { to { opacity: 0 } }",
  ])("accepts %s", async (css) => {
    expect(await lint("components/logos.css", css)).toEqual([]);
  });

  test.each([".foo", ".active"])(
    "reports %s without a class of the file",
    async (selector) => {
      expect(await lint("components/logos.css", `${selector} {}`)).toEqual([
        `"${selector}" has no class starting with "logos"`,
      ]);
    },
  );

  test("reports a component restyling another one", async () => {
    expect(await lint("components/logos.css", ".logos .card {}")).toEqual([
      '".logos .card" styles "card" from base/card.css, give the element its own class',
    ]);
  });

  test("reports a variant not named after the file", async () => {
    expect(await lint("components/logos.css", ".logos.big {}")).toEqual([
      '".logos.big" styles "big", name it "logos-big"',
    ]);
  });

  test("sees classes inside pseudo-classes", async () => {
    expect(await lint("components/logos.css", ".logos:not(.big) {}")).toEqual([
      '".logos:not(.big)" styles "big", name it "logos-big"',
    ]);
  });

  test("reports each selector of a list", async () => {
    expect(
      await lint("components/logos.css", ".logos,\n.foo,\n.bar {}"),
    ).toEqual([
      '".foo" has no class starting with "logos"',
      '".bar" has no class starting with "logos"',
    ]);
  });

  test("lets pages restyle others under their own class", async () => {
    expect(await lint("pages/love.css", ".love .card {}")).toEqual([]);
  });

  test("lets layout restyle others under its own class", async () => {
    expect(await lint("layout/footer.css", ".footer .card {}")).toEqual([]);
  });

  test("reports a page restyling others without its own class", async () => {
    expect(await lint("pages/love.css", ".card {}")).toEqual([
      '".card" has no class starting with "love"',
    ]);
  });
});
