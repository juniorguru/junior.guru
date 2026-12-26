import { describe, it, expect, beforeEach } from "vitest";

// jobs and candidates are imported to catch a second setup of the tag filter
import "../../src/jg/coop/js/jobs";
import "../../src/jg/coop/js/candidates";
import { placeBoxes } from "../../src/jg/coop/js/catalog";

const ids = () =>
  Array.from(
    document.querySelectorAll(".catalog-item"),
    (element) => element.id,
  );

const regularItem = (id, hidden = false) =>
  `<li class="catalog-item tagged" id="${id}"${hidden ? " hidden" : ""}></li>`;

describe("catalog.js", () => {
  it("sets up the tag filter only once", () => {
    document.body.innerHTML = `
      <dl class="catalog-filters noscript">
        <button class="catalog-tag" data-tag="python" data-tag-type="tech" aria-pressed="false" hidden></button>
      </dl>
    `;
    document.dispatchEvent(new Event("DOMContentLoaded"));
    const historyLength = window.history.length;
    document.querySelector(".catalog-tag").click();

    expect(window.history.length).toBe(historyLength + 1);
  });

  describe("placeBoxes()", () => {
    beforeEach(() => {
      document.body.innerHTML = `
        <ul>
          <li class="catalog-item tagged highlighted" id="h1"></li>
          <li class="catalog-item manual highlighted" id="m1"></li>
          <li class="catalog-item catalog-box form" id="form" data-catalog-box-position="1"></li>
          <li class="catalog-item catalog-box club" id="club" data-catalog-box-position="2"></li>
          ${regularItem("r1", true)}
          ${regularItem("r2")}
          ${regularItem("r3", true)}
          ${regularItem("r4")}
          ${regularItem("r5")}
        </ul>
      `;
    });

    it("moves the boxes after the given numbers of visible regular items", () => {
      placeBoxes();

      expect(ids()).toEqual([
        "h1",
        "m1",
        "r1",
        "r2",
        "form",
        "r3",
        "r4",
        "club",
        "r5",
      ]);
    });

    it("moves a box to the end if there aren't enough visible regular items", () => {
      document.querySelector("#r4").hidden = true;
      document.querySelector("#r5").hidden = true;
      placeBoxes();

      expect(ids()).toEqual([
        "h1",
        "m1",
        "r1",
        "r2",
        "form",
        "r3",
        "r4",
        "r5",
        "club",
      ]);
    });

    it("keeps the order of the boxes at the end", () => {
      document.querySelector("#r2").hidden = true;
      document.querySelector("#r4").hidden = true;
      document.querySelector("#r5").hidden = true;
      placeBoxes();

      expect(ids()).toEqual([
        "h1",
        "m1",
        "r1",
        "r2",
        "r3",
        "r4",
        "r5",
        "form",
        "club",
      ]);
    });

    it("does nothing without the boxes", () => {
      document.querySelector("#form").remove();
      document.querySelector("#club").remove();
      placeBoxes();

      expect(ids()).toEqual(["h1", "m1", "r1", "r2", "r3", "r4", "r5"]);
    });
  });
});
