import selectorParser from "postcss-selector-parser";

const parser = selectorParser();

export function walkSelectors(root, callback) {
  root.walkRules((rule) => {
    if (isInKeyframes(rule)) {
      return;
    }
    for (const selector of parser.astSync(rule.selector).nodes) {
      callback(rule, selector);
    }
  });
}

// Includes classes inside pseudo-classes, such as :not(.open)
export function getClasses(node) {
  const classes = [];
  node.walkClasses((classNode) => {
    classes.push(classNode.value);
  });
  return classes;
}

// The nodes of the element being styled, which follow the last combinator
export function getSubject(selector) {
  const start = selector.nodes.findLastIndex(
    (node) => node.type === "combinator",
  );
  return selector.nodes.slice(start + 1);
}

function isInKeyframes(rule) {
  const { parent } = rule;
  return parent.type === "atrule" && /keyframes$/i.test(parent.name);
}
