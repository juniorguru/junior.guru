import { readFileSync } from "node:fs";
import { join } from "node:path";

import stylelint from "stylelint";

import { listStylesheets, locate } from "./files.js";
import { parseImports, sortImports } from "./names.js";

const ruleName = "jg/index-imports";

const messages = stylelint.utils.ruleMessages(ruleName, {
  missing: (path) => `Import "./${path}"`,
  order: (before, after) => `Move "./${before}" before "./${after}"`,
  duplicate: (path) => `"./${path}" is imported twice`,
  notImported: (path) => `Import this file in index.css as "./${path}"`,
});

function checkIndex(root, result, cssDir) {
  const imports = parseImports(root.toString());
  const seen = new Set();
  for (const path of imports) {
    if (seen.has(path)) {
      stylelint.utils.report({
        ruleName,
        result,
        node: root,
        message: messages.duplicate(path),
      });
    }
    seen.add(path);
  }

  for (const path of listStylesheets(cssDir)) {
    if (!seen.has(path)) {
      stylelint.utils.report({
        ruleName,
        result,
        node: root,
        message: messages.missing(path),
      });
    }
  }

  const unique = [...new Set(imports)];
  const sorted = sortImports(unique);
  const mismatch = unique.findIndex((path, i) => path !== sorted[i]);
  if (mismatch !== -1) {
    stylelint.utils.report({
      ruleName,
      result,
      node: root,
      message: messages.order(sorted[mismatch], unique[mismatch]),
    });
  }
}

function checkImported(root, result, cssDir, path) {
  const indexCss = readFileSync(join(cssDir, "index.css"), "utf8");
  if (!parseImports(indexCss).includes(path)) {
    stylelint.utils.report({
      ruleName,
      result,
      node: root,
      message: messages.notImported(path),
    });
  }
}

const rule = (primary) => (root, result) => {
  if (!primary) {
    return;
  }
  const location = locate(root.source?.input?.file);
  if (location === null) {
    return;
  }
  if (location.path === "index.css") {
    checkIndex(root, result, location.cssDir);
  } else {
    checkImported(root, result, location.cssDir, location.path);
  }
};

export default stylelint.createPlugin(ruleName, rule);
