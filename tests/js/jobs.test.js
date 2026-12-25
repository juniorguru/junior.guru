import { describe, it, expect, beforeEach } from "vitest";

import { placeBoxes } from "../../src/jg/coop/js/jobs";

const ids = () =>
  Array.from(
    document.querySelectorAll(".catalog-item"),
    (element) => element.id,
  );

const regularJob = (id, hidden = false) =>
  `<li class="catalog-item tagged" id="${id}"${hidden ? " hidden" : ""}></li>`;

describe("jobs.js", () => {
  describe("placeBoxes()", () => {
    beforeEach(() => {
      document.body.innerHTML = `
        <ul>
          <li class="catalog-item tagged highlighted" id="h1"></li>
          <li class="catalog-item manual highlighted" id="m1"></li>
          <li class="catalog-item jobs-box form" id="form" data-jobs-box-position="1"></li>
          <li class="catalog-item jobs-box club" id="club" data-jobs-box-position="2"></li>
          ${regularJob("r1", true)}
          ${regularJob("r2")}
          ${regularJob("r3", true)}
          ${regularJob("r4")}
          ${regularJob("r5")}
        </ul>
      `;
    });

    it("moves the boxes after the given numbers of visible regular jobs", () => {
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

    it("moves a box to the end if there aren't enough visible regular jobs", () => {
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
