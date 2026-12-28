// @vitest-environment node
import { describe, expect, test } from "vitest";

import { lintProject } from "./helpers.js";

const RULES = { "jg/no-unused": [true, { generated: ["headerlink"] }] };

function lint(css, files = {}, path = "css/base/card.css") {
  return lintProject({ ...files, [path]: css }, path, RULES);
}

describe("jg/no-unused", () => {
  test.each([
    ["web/page.jinja", '<p class="card">'],
    ["web/docs/page.md", "Text {: .card }"],
    ["lib/filters.py", 'CLASS = "card"'],
    ["js/card.js", 'element.classList.add("card");'],
    ["image_templates/card.jinja", '<p class="card">'],
  ])("accepts a class used in %s", async (path, text) => {
    expect(await lint(".card {}", { [path]: text })).toEqual([]);
  });

  test.each(["cli/sync.py", "sync/jobs.py", "models/job.py"])(
    "ignores strings of %s, which produces no markup",
    async (path) => {
      expect(await lint(".card {}", { [path]: 'NAME = "card"' })).toEqual([
        'Class "card" isn\'t used in templates, Python or JS',
      ]);
    },
  );

  test("reports an unused class", async () => {
    expect(await lint(".foo {}")).toEqual([
      'Class "foo" isn\'t used in templates, Python or JS',
    ]);
  });

  test("reports each unused class once per file", async () => {
    expect(await lint(".foo {} .foo:hover {} .a:not(.foo) {}")).toEqual([
      'Class "foo" isn\'t used in templates, Python or JS',
      'Class "a" isn\'t used in templates, Python or JS',
    ]);
  });

  test("accepts a generated class", async () => {
    expect(await lint(".headerlink {}")).toEqual([]);
  });

  test("can't see a class which a template puts together", async () => {
    const files = { "web/a.jinja": '<a class="brand-btn-{{ platform }}">' };
    expect(await lint(".brand-btn-discord {}", files)).toEqual([
      'Class "brand-btn-discord" isn\'t used in templates, Python or JS',
    ]);
  });

  test("accepts a variable used in CSS", async () => {
    const files = { "css/base/box.css": "a { color: var(--foo) }" };
    expect(await lint(":root { --foo: 1 }", files)).toEqual([]);
  });

  test("accepts a variable used in image templates CSS", async () => {
    const files = { "image_templates/a.css": "a { color: var(--foo) }" };
    expect(await lint(":root { --foo: 1 }", files)).toEqual([]);
  });

  test("accepts a variable used in JS", async () => {
    const files = { "js/a.js": 'style.getPropertyValue("--foo");' };
    expect(await lint(":root { --foo: 1 }", files)).toEqual([]);
  });

  test("reports an unused variable once", async () => {
    const css = ":root { --foo: 1 } a { --foo: 2 }";
    expect(await lint(css)).toEqual(['Variable "--foo" isn\'t used']);
  });

  test("accepts used keyframes", async () => {
    const css = "@keyframes foo {} a { animation: 1s foo }";
    expect(await lint(css, { "web/a.html": '<a class="x">' })).toEqual([]);
  });

  test("reports unused keyframes", async () => {
    expect(await lint("@keyframes foo {}")).toEqual([
      'Keyframes "foo" aren\'t used',
    ]);
  });

  test("lints image templates", async () => {
    expect(await lint(".foo {}", {}, "image_templates/a.css")).toEqual([
      'Class "foo" isn\'t used in templates, Python or JS',
    ]);
  });
});
