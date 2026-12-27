import { beforeAll, beforeEach, describe, expect, it } from "vitest";

// not a module: it's a script which `jg compare` adds to the compared pages
beforeAll(async () => {
  await import("../../src/jg/coop/cli/compare.js");
});

beforeEach(() => {
  document.head.innerHTML = "";
  document.body.innerHTML = "";
  window.jsClasses = [];
});

function classesOf(selector) {
  return [...document.querySelector(selector).classList];
}

describe("compare.js", () => {
  describe("toggleState()", () => {
    it("forces states on all elements and takes them back", () => {
      document.body.innerHTML = "<p></p>";

      window.toggleState(["hover"], true);
      expect(classesOf("p")).toEqual(["forced-hover"]);

      window.toggleState(["hover"], false);
      expect(classesOf("p")).toEqual([]);
    });

    it("keeps rules for disabled elements which are disabled anyway", () => {
      document.body.innerHTML = "<button disabled></button>";

      window.toggleState([], false);

      expect(classesOf("button")).toEqual(["forced-disabled"]);
    });

    it("keeps rules for elements which already have a class added by JS", () => {
      document.body.innerHTML = '<p class="open"></p>';
      window.jsClasses = ["open"];

      window.toggleState([], false);

      expect(classesOf("p")).toEqual(["open", "forced-class-open"]);
    });
  });

  describe("toggleHidden()", () => {
    it("shows hidden elements and hides them again", () => {
      document.body.innerHTML = '<p hidden="until-found"></p>';
      const paragraph = document.querySelector("p");

      window.toggleHidden(true);
      expect(paragraph.hasAttribute("hidden")).toBe(false);

      window.toggleHidden(false);
      expect(paragraph.getAttribute("hidden")).toBe("until-found");
    });
  });

  describe("listInlineProperties()", () => {
    it("lists properties of style attributes, but not custom ones", () => {
      document.body.innerHTML =
        '<p style="letter-spacing: 1px; --gap: 2px"></p><p style="order: 1; letter-spacing: 0"></p>';

      expect(window.listInlineProperties()).toEqual([
        "letter-spacing",
        "order",
      ]);
    });
  });

  describe("listProperties()", () => {
    it("lists properties of stylesheets and those which differ between states", () => {
      document.head.innerHTML =
        "<style>p { margin-top: 1px } a.forced-hover { opacity: 0 }</style>";

      const [all, state] = window.listProperties();

      expect(all).toEqual(["width", "height", "margin-top", "opacity"]);
      expect(state).toEqual(["width", "height", "opacity"]);
    });
  });
});
