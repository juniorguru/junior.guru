// @vitest-environment jsdom
import { describe, it, expect, vi, afterEach } from "vitest";

import {
  debounce,
  getActiveIndex,
  getColumnsCount,
  getControlLabel,
  parseCssDuration,
} from "../../src/jg/coop/js/blockquotes";

describe("blockquotes.js", () => {
  describe("parseCssDuration()", () => {
    it.each([
      ["4s", 4000],
      ["0.5s", 500],
      [".5s", 500],
      ["300ms", 300],
      ["  2s  ", 2000],
      ["", 1000],
      ["fast", 1000],
      ["5", 1000],
    ])("parses %j", (value, expected) => {
      expect(parseCssDuration(value, 1000)).toBe(expected);
    });
  });

  describe("getActiveIndex()", () => {
    it.each([
      [0, 0],
      [2, 2],
      [3, 0],
      [4, 1],
    ])("returns active index for %i", (index, expected) => {
      expect(getActiveIndex(index, 3)).toBe(expected);
    });
  });

  describe("getColumnsCount()", () => {
    it.each([
      [true, false, 2],
      [false, false, 1],
      [true, true, 1],
      [false, true, 1],
    ])(
      "returns columns for wide=%s single=%s",
      (isWide, isSingle, expected) => {
        expect(getColumnsCount(isWide, isSingle)).toBe(expected);
      },
    );
  });

  describe("getControlLabel()", () => {
    it("names the person", () => {
      expect(getControlLabel(0, "Josef B.")).toBe("Zobrazit recenzi: Josef B.");
    });

    it("numbers the testimonial if there is no name", () => {
      expect(getControlLabel(2, "")).toBe("Zobrazit recenzi 3");
    });
  });

  describe("debounce()", () => {
    afterEach(() => {
      vi.useRealTimers();
    });

    it("calls the function once after the calls stop", () => {
      vi.useFakeTimers();
      const fn = vi.fn();
      const debounced = debounce(fn, 100);

      debounced(1);
      vi.advanceTimersByTime(50);
      debounced(2);
      vi.advanceTimersByTime(100);

      expect(fn.mock.calls).toEqual([[2]]);
    });
  });

  describe("setup", () => {
    afterEach(() => {
      vi.unstubAllGlobals();
      document.body.innerHTML = "";
    });

    it("turns animated rolls to carousels", () => {
      vi.stubGlobal("matchMedia", () => ({
        matches: true,
        addEventListener: () => {},
      }));
      document.body.innerHTML = `
        <div class="blockquotes-roll blockquotes-roll-animated">
          <div class="blockquote-container">a</div>
          <div class="blockquote-container">b</div>
        </div>
      `;

      document.dispatchEvent(new Event("DOMContentLoaded"));

      expect(document.querySelector(".blockquotes-roll-stage")).not.toBeNull();
    });
  });
});
