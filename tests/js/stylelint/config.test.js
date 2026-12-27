// @vitest-environment node
import { fileURLToPath } from "node:url";

import stylelint from "stylelint";
import { describe, expect, test } from "vitest";

const ROOT = fileURLToPath(new URL("../../../", import.meta.url));

// Lints the snippet as if it was the file, with the real configuration
async function lint(path, code) {
  const result = await stylelint.lint({
    code,
    codeFilename: `${ROOT}src/jg/coop/css/${path}`,
    configFile: `${ROOT}.stylelintrc`,
    cwd: ROOT,
  });
  return result.results[0].warnings.map((warning) => warning.rule);
}

describe(".stylelintrc", () => {
  test.each([
    ["@layer a;", "at-rule-disallowed-list"],
    [
      "@container (width >= 576px) {\n  .logos {\n    top: 0;\n  }\n}",
      "at-rule-disallowed-list",
    ],
    [
      "@scope (.logos) {\n  .logos-item {\n    top: 0;\n  }\n}",
      "at-rule-disallowed-list",
    ],
    [".logos:has(.logos-item) {\n  top: 0;\n}", "plugin/use-baseline"],
    [".logos {\n  height: 100dvh;\n}", "unit-disallowed-list"],
    [".logos {\n  width: 100svw;\n}", "unit-disallowed-list"],
    [
      ".logos {\n  color: color-mix(in srgb, var(--color-dark), transparent);\n}",
      "plugin/use-baseline",
    ],
    ["audio {\n  top: 0;\n}", "jg/class-ownership"],
    ['.logos [class|="logos"] {\n  top: 0;\n}', "jg/class-ownership"],
    [
      ".logos {\n  font: 700 1rem serif;\n}",
      "declaration-property-value-allowed-list",
    ],
    ...["vw", "vh", "%"].map((unit) => [
      `.logos {\n  font-size: 4${unit};\n}`,
      "declaration-property-unit-disallowed-list",
    ]),
    ...["vw", "vh"].map((unit) => [
      `.logos {\n  line-height: 4${unit};\n}`,
      "declaration-property-unit-disallowed-list",
    ]),
  ])("rejects %s", async (code, rule) => {
    expect(await lint("components/logos.css", code)).toContain(rule);
  });

  test.each([
    ".logos {\n  hyphens: none;\n  outline: 0;\n}",
    ".logos:focus-visible {\n  top: 0;\n}",
    ".logos {\n  height: 100vh;\n  user-select: none;\n}",
    ".logos {\n  font: inherit;\n}",
  ])("accepts %s", async (code) => {
    expect(await lint("components/logos.css", code)).toEqual([]);
  });

  test.each(["components", "pages", "layout"])(
    "rejects a variable of the scale defined in %s",
    async (folder) => {
      const code = ":root {\n  --z-index-above-link: 2;\n}";
      expect(await lint(`${folder}/candidates.css`, code)).toContain(
        "property-disallowed-list",
      );
    },
  );

  test.each(["space", "font", "radius"])(
    "rejects a component defining --%s-*",
    async (scale) => {
      const code = `.logos {\n  --${scale}-odd: 3px;\n}`;
      expect(await lint("components/logos.css", code)).toContain(
        "property-disallowed-list",
      );
    },
  );
});
