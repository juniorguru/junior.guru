// @vitest-environment node
import stylelint from "stylelint";
import { describe, expect, test } from "vitest";

import { walkSelectors } from "../../../stylelint-plugin/selectors.js";

// A rule which collects the selectors, so that stylelint parses the code
async function collect(code) {
  const selectors = [];
  const collector = stylelint.createPlugin("test/collect", () => (root) => {
    walkSelectors(root, (rule, selector) => {
      selectors.push(selector.toString().trim());
    });
  });
  await stylelint.lint({
    code,
    config: { plugins: [collector], rules: { "test/collect": true } },
  });
  return selectors;
}

describe("walkSelectors", () => {
  test("visits each selector of a list, in media queries too", async () => {
    expect(
      await collect(
        ".a,\n.b .c {}\n@media (width >= 576px) { .d:not(.e, .f) {} }",
      ),
    ).toEqual([".a", ".b .c", ".d:not(.e, .f)"]);
  });

  test.each(["keyframes", "-webkit-keyframes"])(
    "skips selectors in @%s",
    async (name) => {
      expect(
        await collect(`@${name} a { from {} 50% {} to {} } .b {}`),
      ).toEqual([".b"]);
    },
  );
});
