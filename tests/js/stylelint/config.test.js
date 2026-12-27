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
    ["@container (width >= 576px) {\n  .logos {\n    top: 0;\n  }\n}", "at-rule-disallowed-list"],
    ["@scope (.logos) {\n  .logos-item {\n    top: 0;\n  }\n}", "at-rule-disallowed-list"],
    [".logos:has(.logos-item) {\n  top: 0;\n}", "plugin/use-baseline"],
    [".logos {\n  height: 100dvh;\n}", "unit-disallowed-list"],
    [".logos {\n  width: 100svw;\n}", "unit-disallowed-list"],
    [
      ".logos {\n  color: color-mix(in srgb, var(--color-dark), transparent);\n}",
      "plugin/use-baseline",
    ],
  ])("rejects %s", async (code, rule) => {
    expect(await lint("components/logos.css", code)).toContain(rule);
  });

  test.each([
    ".logos {\n  hyphens: none;\n  outline: 0;\n}",
    ".logos:focus-visible {\n  top: 0;\n}",
    ".logos {\n  height: 100vh;\n  user-select: none;\n}",
  ])("accepts %s", async (code) => {
    expect(await lint("components/logos.css", code)).toEqual([]);
  });
});
