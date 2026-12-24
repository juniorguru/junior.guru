import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  getTooltipPosition,
  setupTooltips,
} from "../../src/jg/coop/js/tooltip";

const VIEWPORT = { width: 1000, height: 800 };
const TOOLTIP = { width: 200, height: 50 };

const rect = (left, top) => ({ left, top, width: 100, height: 20 });
const setup = () => setupTooltips(document.querySelectorAll("button"));
const fire = (element, type) => element.dispatchEvent(new Event(type));
const getTooltip = () => document.querySelector(".tooltip");
const isShown = () => getTooltip().dataset.shown === "true";

describe("getTooltipPosition()", () => {
  it("centers the tooltip below the element", () => {
    expect(getTooltipPosition(rect(400, 100), TOOLTIP, VIEWPORT)).toEqual({
      left: 350,
      top: 126,
      arrow: 100,
      isAbove: false,
    });
  });

  it("keeps the tooltip from overflowing on the left", () => {
    expect(getTooltipPosition(rect(10, 100), TOOLTIP, VIEWPORT)).toEqual({
      left: 0,
      top: 126,
      arrow: 60,
      isAbove: false,
    });
  });

  it("keeps the tooltip from overflowing on the right", () => {
    expect(getTooltipPosition(rect(890, 100), TOOLTIP, VIEWPORT)).toEqual({
      left: 800,
      top: 126,
      arrow: 140,
      isAbove: false,
    });
  });

  it("puts the tooltip above if it doesn't fit below", () => {
    expect(getTooltipPosition(rect(400, 770), TOOLTIP, VIEWPORT)).toEqual({
      left: 350,
      top: 714,
      arrow: 100,
      isAbove: true,
    });
  });

  it("stays below if it doesn't fit above either", () => {
    const { isAbove } = getTooltipPosition(rect(400, 20), TOOLTIP, {
      width: 1000,
      height: 60,
    });
    expect(isAbove).toBe(false);
  });
});

describe("setupTooltips()", () => {
  let first;
  let second;

  beforeEach(() => {
    // jsdom doesn't implement popovers
    HTMLElement.prototype.popover = null;
    HTMLElement.prototype.showPopover = vi.fn(function () {
      this.dataset.shown = "true";
    });
    HTMLElement.prototype.hidePopover = vi.fn(function () {
      this.dataset.shown = "false";
    });
    document.body.innerHTML = `
      <button title="First help">First</button>
      <button title="Second help">Second</button>
    `;
    [first, second] = document.querySelectorAll("button");
  });

  afterEach(() => {
    delete HTMLElement.prototype.popover;
    delete HTMLElement.prototype.showPopover;
    delete HTMLElement.prototype.hidePopover;
  });

  it("replaces the browser's own tooltip", () => {
    setup();
    expect(first.hasAttribute("title")).toBe(false);
  });

  it.each(["mouseenter", "focus"])("shows on %s", (type) => {
    setup();
    fire(first, type);
    expect([isShown(), getTooltip().textContent]).toEqual([true, "First help"]);
  });

  it.each(["mouseleave", "blur"])("hides on %s", (type) => {
    setup();
    fire(first, "mouseenter");
    fire(first, type);
    expect(isShown()).toBe(false);
  });

  it("stays while the element has focus and the mouse leaves", () => {
    setup();
    first.focus();
    fire(first, "mouseenter");
    fire(first, "mouseleave");
    expect(isShown()).toBe(true);
  });

  it("hides on Escape", () => {
    setup();
    fire(first, "mouseenter");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    expect(isShown()).toBe(false);
  });

  it("describes the element only while shown", () => {
    setup();
    fire(first, "mouseenter");
    const describedBy = first.getAttribute("aria-describedby");
    fire(first, "mouseleave");
    expect([describedBy, first.hasAttribute("aria-describedby")]).toEqual([
      getTooltip().id,
      false,
    ]);
  });

  it("moves to another element", () => {
    setup();
    first.focus();
    fire(second, "mouseenter");
    expect([
      getTooltip().textContent,
      first.hasAttribute("aria-describedby"),
    ]).toEqual(["Second help", false]);
  });

  it("isn't hidden by leaving an element it no longer belongs to", () => {
    setup();
    fire(first, "mouseenter");
    fire(second, "mouseenter");
    fire(first, "mouseleave");
    expect(isShown()).toBe(true);
  });

  it("keeps the browser's own tooltip where popovers aren't supported", () => {
    delete HTMLElement.prototype.popover;
    setup();
    expect([first.title, getTooltip()]).toEqual(["First help", null]);
  });

  it("adds nothing to pages without tooltips", () => {
    setupTooltips([]);
    expect(getTooltip()).toBe(null);
  });
});
