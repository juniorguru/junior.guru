import stylelint from "stylelint";

import { listStylesheets, locate } from "./files.js";
import { findOwner, getFileName } from "./names.js";
import { getClasses, getSubject, walkSelectors } from "./selectors.js";

const ruleName = "jg/class-ownership";

const messages = stylelint.utils.ruleMessages(ruleName, {
  noOwnClass: (selector, name) =>
    `"${selector}" has no class starting with "${name}"`,
  restyles: (selector, className, owner) =>
    `"${selector}" styles "${className}" from ${owner}, give the element its own class`,
  unnamed: (selector, className, name) =>
    `"${selector}" styles "${className}", name it "${name}-${className}"`,
});

// Files in these folders may restyle classes of other files under their own class
const MAY_RESTYLE = ["pages/", "layout/"];

function checkSelector(selector, path, paths, shared) {
  const classes = getClasses(selector);
  if (classes.length === 0) {
    return null;
  }
  const text = selector.toString().trim();
  const name = getFileName(path);
  const isOwn = (className) => findOwner(className, paths) === path;
  if (!classes.some(isOwn)) {
    return messages.noOwnClass(text, name);
  }
  const foreign = MAY_RESTYLE.some((folder) => path.startsWith(folder))
    ? classes.find(
        (className) =>
          findOwner(className, paths) === null && !shared.includes(className),
      )
    : getSubject(selector)
        .flatMap((node) =>
          node.type === "class"
            ? [node.value]
            : node.walk
              ? getClasses(node)
              : [],
        )
        .find((className) => !isOwn(className) && !shared.includes(className));
  if (foreign === undefined) {
    return null;
  }
  const owner = findOwner(foreign, paths);
  return owner === null
    ? messages.unnamed(text, foreign, name)
    : messages.restyles(text, foreign, owner);
}

const rule =
  (primary, secondary = {}) =>
  (root, result) => {
    if (!primary) {
      return;
    }
    const location = locate(root.source?.input?.file);
    if (location === null) {
      return;
    }
    const paths = listStylesheets(location.cssDir);
    const shared = secondary.shared ?? [];
    walkSelectors(root, (node, selector) => {
      const message = checkSelector(selector, location.path, paths, shared);
      if (message !== null) {
        stylelint.utils.report({ ruleName, result, node, message });
      }
    });
  };

export default stylelint.createPlugin(ruleName, rule);
