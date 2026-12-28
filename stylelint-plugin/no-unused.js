import stylelint from "stylelint";

import { locatePackage, readNames } from "./files.js";
import { getClasses, walkSelectors } from "./selectors.js";

const ruleName = "jg/no-unused";

const messages = stylelint.utils.ruleMessages(ruleName, {
  unusedClass: (name) =>
    `Class "${name}" isn't used in templates, Python or JS`,
  unusedVariable: (name) => `Variable "${name}" isn't used`,
  unusedKeyframes: (name) => `Keyframes "${name}" aren't used`,
});

const rule =
  (primary, secondary = {}) =>
  (root, result) => {
    if (!primary) {
      return;
    }
    const packageDir = locatePackage(root.source?.input?.file);
    if (packageDir === null) {
      return;
    }
    const { source, css } = readNames(packageDir);
    const generated = new Set(secondary.generated);
    const reported = new Set();
    const report = (node, message) => {
      if (!reported.has(message)) {
        reported.add(message);
        stylelint.utils.report({ ruleName, result, node, message });
      }
    };

    walkSelectors(root, (node, selector) => {
      for (const name of getClasses(selector)) {
        if (!source.has(name) && !generated.has(name)) {
          report(node, messages.unusedClass(name));
        }
      }
    });
    root.walkDecls(/^--/, (node) => {
      if (!css.has(node.prop) && !source.has(node.prop)) {
        report(node, messages.unusedVariable(node.prop));
      }
    });
    root.walkAtRules(/keyframes$/i, (node) => {
      if (!css.has(node.params) && !source.has(node.params)) {
        report(node, messages.unusedKeyframes(node.params));
      }
    });
  };

export default stylelint.createPlugin(ruleName, rule);
