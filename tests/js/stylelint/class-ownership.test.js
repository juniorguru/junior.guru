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
  test.each([".logos-item.active .bi {}", ".logos > :first-child {}"])(
    "accepts %s",
    async (css) => {
      expect(await lint("components/logos.css", css)).toEqual([]);
    },
  );

  test.each(["audio", ":root", "[hidden]"])(
    "reports %s without a class",
    async (selector) => {
      expect(await lint("components/logos.css", `${selector} {}`)).toEqual([
        `"${selector}" has no class, start it with one of "logos"`,
      ]);
    },
  );

  test("accepts a selector without a class in base", async () => {
    expect(await lint("base/card.css", "audio {}")).toEqual([]);
  });

  test.each([
    ["components/logos.css", '.logos[class=""]'],
    ["components/logos.css", '.logos:not([class*="big"])'],
    ["base/card.css", '[class^="card"]'],
  ])(
    "reports matching the class attribute in %s: %s",
    async (path, selector) => {
      expect(await lint(path, `${selector} {}`)).toEqual([
        `"${selector}" matches the class attribute as text, use a class selector`,
      ]);
    },
  );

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

  test("sees a restyled class inside a pseudo-class of the element", async () => {
    expect(
      await lint("components/logos.css", ".logos-item:not(.card) {}"),
    ).toEqual([
      '".logos-item:not(.card)" styles "card" from base/card.css, give the element its own class',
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

  test.each([
    ["base/card.css", "card"],
    ["components/logos.css", "logos"],
  ])("reports a variant of an ancestor in %s", async (path, name) => {
    const selector = `.${name}.big .${name}-item`;
    expect(await lint(path, `${selector} {}`)).toEqual([
      `"${selector}" styles "big", name it "${name}-big"`,
    ]);
  });

  test("accepts a class of another file on an ancestor", async () => {
    expect(await lint("components/logos.css", ".card .logos-item {}")).toEqual(
      [],
    );
  });

  test("lets pages restyle others under their own class", async () => {
    expect(await lint("pages/love.css", ".love .card {}")).toEqual([]);
  });

  test("lets layout restyle others under its own class", async () => {
    expect(await lint("layout/footer.css", ".footer .card {}")).toEqual([]);
  });

  test.each(["pages/love.css", "layout/love.css"])(
    "reports a variant not named after its component in %s",
    async (path) => {
      expect(await lint(path, ".love.big {}")).toEqual([
        '".love.big" styles "big", name it "love-big"',
      ]);
    },
  );

  test("reports a variant of an ancestor in pages", async () => {
    expect(await lint("pages/love.css", ".love.big .love-item {}")).toEqual([
      '".love.big .love-item" styles "big", name it "love-big"',
    ]);
  });

  test("lets pages use shared classes on the element", async () => {
    expect(await lint("pages/love.css", ".love.active {}")).toEqual([]);
  });

  test("reports a page restyling others without its own class", async () => {
    expect(await lint("pages/love.css", ".card {}")).toEqual([
      '".card" has no class starting with "love"',
    ]);
  });
});
