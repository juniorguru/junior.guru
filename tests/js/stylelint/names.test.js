// @vitest-environment node
import { describe, expect, test } from "vitest";

import {
  extractCssNames,
  extractNames,
  findOwner,
  sortImports,
} from "../../../stylelint-plugin/names.js";

describe("sortImports", () => {
  const expected = [
    "base/variables.css",
    "base/reset.css",
    "base/box.css",
    "base/helpers.css",
    "bootstrap-icons/font/bootstrap-icons.css",
    "lite-youtube-embed/src/lite-yt-embed.css",
    "components/article.css",
    "components/logos.css",
    "pages/job.css",
    "layout/footer.css",
    "standout.css",
  ];

  test("sorts paths in any order", () => {
    const shuffled = [
      "standout.css",
      "layout/footer.css",
      "pages/job.css",
      "components/logos.css",
      "components/article.css",
      "lite-youtube-embed/src/lite-yt-embed.css",
      "bootstrap-icons/font/bootstrap-icons.css",
      "base/helpers.css",
      "base/box.css",
      "base/reset.css",
      "base/variables.css",
    ];
    expect(sortImports(shuffled)).toEqual(expected);
    expect(sortImports(shuffled.toReversed())).toEqual(expected);
  });

  test("compares names without .css", () => {
    expect(
      sortImports(["components/document-toc.css", "components/document.css"]),
    ).toEqual(["components/document.css", "components/document-toc.css"]);
  });

  test("throws on a file in an unknown folder, naming it", () => {
    expect(() => sortImports(["unknown/thing.css"])).toThrow(
      /unknown\/thing\.css/,
    );
  });
});

describe("findOwner", () => {
  const paths = [
    "base/card.css",
    "components/card-badge.css",
    "components/link-cards.css",
    "components/logos.css",
  ];

  test.each([
    ["card-header", "base/card.css"],
    ["card-badge", "components/card-badge.css"],
    ["card-badge-text", "components/card-badge.css"],
    ["link-card-title", "components/link-cards.css"],
    ["link-cards", "components/link-cards.css"],
    ["logos-item", "components/logos.css"],
    ["cardinal", null],
  ])("finds the owner of %s", (className, owner) => {
    expect(findOwner(className, paths)).toBe(owner);
  });

  test("prefers the exact name to a singular of the same length", () => {
    expect(findOwner("job-title", ["pages/jobs.css", "pages/job.css"])).toBe(
      "pages/job.css",
    );
  });

  test("matches the singular of a name ending with ies", () => {
    expect(findOwner("diary-date", ["pages/diaries.css"])).toBe(
      "pages/diaries.css",
    );
  });
});

describe("extractNames", () => {
  test.each([
    [".html", '<p class="note wide">text</p>', ["note", "wide"], ["text"]],
    [".jinja", "{{ img(path, class='card-image') }}", ["card-image"], []],
    [".jinja", '<li class="{% if x %}open{% endif %}">', ["open"], []],
    [".html", "<script>el.classList.add('seen')</script>", ["seen"], []],
    [
      ".html",
      '<fieldset class="profile {% if placement == "jobs" %}profile-jobs{% endif %}">',
      ["profile", "profile-jobs"],
      ["fieldset"],
    ],
    [
      ".html",
      '<div style="{{ styles["a"] }}; --gap: 1px">text</div>',
      ["--gap"],
      ["text"],
    ],
    [".md", "Text {: .lead }", ["lead"], ["Text"]],
    [".md", "just a note", [], ["note"]],
    [
      ".md",
      '<div style="--student-pass-color: red">',
      ["--student-pass-color"],
      [],
    ],
    [".py", 'x = "tooltip above"', ["tooltip", "above"], []],
    [".js", "const x = `tooltip above`;", ["tooltip", "above"], []],
    [".py", "const above = 1", [], ["above", "const"]],
    [".js", "const above = 1", [], ["above", "const"]],
  ])("finds names in %s: %s", (extension, text, present, absent) => {
    const names = extractNames(text, extension);
    expect([...present, ...absent].filter((name) => names.has(name))).toEqual(
      present,
    );
  });

  test.each([
    [".py", '# "banana"\nx = "apple"'],
    [".py", 'def f():\n    # not "banana", it\'s gone\n    return "apple"'],
    [".js", '// "banana"\nconst x = "apple";'],
    [".js", '  // `banana`\n  const x = "apple";'],
  ])("ignores whole-line comments in %s: %s", (extension, text) => {
    const names = extractNames(text, extension);
    expect(["apple", "banana"].filter((name) => names.has(name))).toEqual([
      "apple",
    ]);
  });

  test.each([
    [".py", 'x = "#apple"'],
    [".js", 'const x = "//apple";'],
  ])("keeps comment signs within a line of %s", (extension, text) => {
    expect(extractNames(text, extension).has("apple")).toBe(true);
  });

  test.each([".html", ".jinja", ".md"])(
    "ignores commented out markup in %s",
    (extension) => {
      const text = `
        {# <p class="jinja-gone">
          text</p> #}
        <!-- <p class="html-gone">
          text</p> -->
        <p class="kept">text</p>
      `;
      const names = extractNames(text, extension);
      expect(
        ["jinja-gone", "html-gone", "kept"].filter((name) => names.has(name)),
      ).toEqual(["kept"]);
    },
  );

  test("gives up quickly on an unclosed value full of Jinja", () => {
    const text = `class="${"{% if x %}{{ y }}".repeat(100)}`;
    expect(extractNames(text, ".html").has("y")).toBe(true);
  });

  test("throws on an unknown extension", () => {
    expect(() => extractNames("", ".txt")).toThrow(/\.txt/);
  });
});

describe("extractCssNames", () => {
  test("finds variables used with var(), also as a fallback", () => {
    expect([...extractCssNames("a { color: var(--a, var(--b)) }")]).toEqual([
      "--a",
      "--b",
    ]);
  });

  test("doesn't count a definition of a variable as its use", () => {
    expect(extractCssNames("a { --c: 1 }").has("--c")).toBe(false);
  });

  test.each(["a { animation: 1s pulse }", "a { animation-name: pulse }"])(
    "finds keyframes in %s",
    (css) => {
      expect(extractCssNames(css).has("pulse")).toBe(true);
    },
  );

  test("ignores comments", () => {
    expect(extractCssNames("/* var(--a) */").has("--a")).toBe(false);
  });
});
