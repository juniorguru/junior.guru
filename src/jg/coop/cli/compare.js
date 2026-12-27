// all properties set by stylesheets, and the subset which can differ between states
window.listProperties = () => {
  const names = new Set(["width", "height"]);
  const stateNames = new Set(["width", "height"]);
  let stateVariables = false;
  const visit = (rules, inState) => {
    for (const rule of rules) {
      const isState = inState || (rule.selectorText ?? "").includes(".forced-");
      for (const name of rule.style ?? []) {
        if (name.startsWith("--")) {
          stateVariables ||= isState;
        } else {
          names.add(name);
          if (isState) stateNames.add(name);
        }
      }
      if (rule.cssRules) visit(rule.cssRules, isState);
    }
  };
  for (const sheet of document.styleSheets) visit(sheet.cssRules, false);
  // colors follow currentColor, and a variable can end up in any property
  const state = [...names].filter(
    (n) =>
      stateVariables ||
      stateNames.has(n) ||
      n.includes("color") ||
      n === "fill" ||
      n === "stroke",
  );
  return [[...names], state];
};
// elements can set properties which no stylesheet does
window.listInlineProperties = () => {
  const names = new Set();
  for (const element of document.querySelectorAll("[style]")) {
    for (const name of element.style) {
      if (!name.startsWith("--")) names.add(name);
    }
  }
  return [...names];
};
window.listAtRules = () => {
  const result = [];
  const visit = (rules, href) => {
    for (const rule of rules) {
      if (rule instanceof CSSKeyframesRule || rule instanceof CSSFontFaceRule) {
        result.push([href, rule.cssText]);
      } else if (rule.cssRules) {
        visit(rule.cssRules, href);
      }
    }
  };
  for (const sheet of document.styleSheets) visit(sheet.cssRules, sheet.href);
  return result;
};
window.visitStyles = (properties, visit) => {
  const skip =
    "svg.rough-annotation, svg.rough-annotation *, script, style, head, head *";
  for (const element of document.querySelectorAll("*")) {
    if (element.matches(skip)) continue;
    for (const pseudo of [
      null,
      "::before",
      "::after",
      "::marker",
      "::placeholder",
      "::backdrop",
    ]) {
      if (pseudo === "::backdrop" && element.tagName !== "DIALOG") continue;
      const style = getComputedStyle(element, pseudo);
      if (
        (pseudo === "::before" || pseudo === "::after") &&
        style.content === "none"
      ) {
        visit(element, pseudo, "");
        continue;
      }
      if (pseudo === "::placeholder" && element.tagName !== "INPUT") continue;
      if (
        pseudo === "::marker" &&
        style.display !== "list-item" &&
        element.tagName !== "LI"
      )
        continue;
      let text = "";
      for (const p of properties) text += `${style.getPropertyValue(p)}\n`;
      visit(element, pseudo, text);
    }
  }
};
window.hashStyles = (properties = window.comparedProperties) => {
  document.getAnimations().forEach((animation) => animation.cancel());
  const hashes = [];
  // most elements look like many others, so each distinct style is hashed only once
  const cache = new Map();
  window.visitStyles(properties, (element, pseudo, text) => {
    // the tag, so that elements which don't correspond by position get reported
    const value = element.tagName + pseudo + text;
    let hash = cache.get(value);
    if (hash === undefined) {
      hash = 5381;
      for (let i = 0; i < value.length; i++)
        hash = (hash * 33 + value.charCodeAt(i)) | 0;
      cache.set(value, hash);
    }
    hashes.push(hash);
  });
  return hashes;
};
// call right after hashStyles(), in the same state of the page
window.describeStyles = (indexes, properties = window.comparedProperties) => {
  const wanted = new Set(indexes);
  const result = [];
  let index = 0;
  window.visitStyles(properties, (element, pseudo, text) => {
    if (wanted.has(index++)) {
      const classes = [...element.classList].filter(
        (c) => !c.startsWith("forced-"),
      );
      const name =
        element.tagName.toLowerCase() + classes.map((c) => `.${c}`).join("");
      const values = text.split("\n");
      const named =
        text && properties.map((p, i) => `${p}:${values[i]}`).join("\n");
      result.push([name + (pseudo ?? ""), named]);
    }
  });
  return result;
};
window.toggleState = (names, on) => {
  for (const element of document.querySelectorAll("*")) {
    for (const name of names) element.classList.toggle(`forced-${name}`, on);
  }
  // the rules are rewritten, so keep them for elements which naturally match
  for (const element of document.querySelectorAll(":disabled")) {
    element.classList.add("forced-disabled");
  }
  for (const name of window.jsClasses) {
    for (const element of document.querySelectorAll(`.${name}`)) {
      element.classList.add(`forced-class-${name}`);
    }
  }
};
window.toggleHidden = (on) => {
  if (on) {
    window.shown = [...document.querySelectorAll("[hidden]")].map((e) => [
      e,
      e.getAttribute("hidden"),
    ]);
    for (const [element] of window.shown) element.removeAttribute("hidden");
  } else {
    for (const [element, value] of window.shown)
      element.setAttribute("hidden", value);
  }
};
