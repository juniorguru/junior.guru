// @vitest-environment node
import { describe, expect, test } from "vitest";

import { lintProject } from "./helpers.js";

const RULES = { "jg/index-imports": true };

const STYLESHEETS = [
  "base/variables.css",
  "base/reset.css",
  "base/helpers.css",
  "components/article.css",
  "components/logos.css",
  "pages/job.css",
  "layout/footer.css",
  "standout.css",
];

const indexCss = (paths) =>
  paths.map((path) => `@import "./${path}";`).join("\n");

const project = (imports) => ({
  "css/index.css": indexCss(imports),
  ...Object.fromEntries(STYLESHEETS.map((path) => [`css/${path}`, "a {}"])),
});

const SORTED_IMPORTS = [
  "base/variables.css",
  "base/reset.css",
  "base/helpers.css",
  "components/article.css",
  "components/logos.css",
  "pages/job.css",
  "layout/footer.css",
  "standout.css",
];

const commentOutLogos = () => {
  const files = project(SORTED_IMPORTS);
  const line = '@import "./components/logos.css";';
  files["css/index.css"] = files["css/index.css"].replace(
    line,
    `/*\n${line}\n*/`,
  );
  return files;
};

describe("jg/index-imports", () => {
  test("passes when all files are imported in the right order", async () => {
    const warnings = await lintProject(
      project(SORTED_IMPORTS),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual([]);
  });

  test("reports a file which index.css misses", async () => {
    const imports = SORTED_IMPORTS.filter(
      (path) => path !== "components/logos.css",
    );
    const warnings = await lintProject(
      project(imports),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual(['Import "./components/logos.css"']);
  });

  test("reports a file imported before one which sorts first", async () => {
    const imports = [...SORTED_IMPORTS];
    imports.splice(3, 2, "components/logos.css", "components/article.css");
    const warnings = await lintProject(
      project(imports),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual([
      'Move "./components/article.css" before "./components/logos.css"',
    ]);
  });

  test("reports a file imported twice", async () => {
    const imports = [...SORTED_IMPORTS, "components/logos.css"];
    const warnings = await lintProject(
      project(imports),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual(['"./components/logos.css" is imported twice']);
  });

  test("reports a linted file which index.css misses", async () => {
    const imports = SORTED_IMPORTS.filter(
      (path) => path !== "components/logos.css",
    );
    const warnings = await lintProject(
      project(imports),
      "css/components/logos.css",
      RULES,
    );
    expect(warnings).toEqual([
      'Import this file in index.css as "./components/logos.css"',
    ]);
  });

  test("reports a file whose import is commented out", async () => {
    const warnings = await lintProject(
      commentOutLogos(),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual(['Import "./components/logos.css"']);
  });

  test("reports a linted file whose import is commented out", async () => {
    const warnings = await lintProject(
      commentOutLogos(),
      "css/components/logos.css",
      RULES,
    );
    expect(warnings).toEqual([
      'Import this file in index.css as "./components/logos.css"',
    ]);
  });

  test("sees all imports on one line", async () => {
    const files = project(SORTED_IMPORTS);
    files["css/index.css"] = files["css/index.css"].replaceAll("\n", " ");
    const warnings = await lintProject(files, "css/index.css", RULES);
    expect(warnings).toEqual([]);
  });

  test("reports one move when three files are out of order", async () => {
    const imports = [...SORTED_IMPORTS];
    imports.splice(
      3,
      3,
      "components/logos.css",
      "pages/job.css",
      "components/article.css",
    );
    const warnings = await lintProject(
      project(imports),
      "css/index.css",
      RULES,
    );
    expect(warnings).toEqual([
      'Move "./components/article.css" before "./components/logos.css"',
    ]);
  });

  test("ignores files outside css/", async () => {
    const warnings = await lintProject(
      { "image_templates/sponsor.css": "a {}" },
      "image_templates/sponsor.css",
      RULES,
    );
    expect(warnings).toEqual([]);
  });
});
