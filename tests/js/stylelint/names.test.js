// @vitest-environment node
import { describe, expect, test } from "vitest";

import { sortImports } from "../../../stylelint-plugin/names.js";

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
