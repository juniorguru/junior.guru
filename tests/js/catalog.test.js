import { describe, it, expect } from "vitest";

import "../../src/jg/coop/js/jobs";
import "../../src/jg/coop/js/candidates";
import "../../src/jg/coop/js/catalog";

describe("catalog.js", () => {
  it("toggles a tag only once on click", () => {
    document.body.innerHTML = `
      <dl class="catalog-filters noscript">
        <button class="catalog-tag" data-tag="python" data-tag-type="tech" aria-pressed="false" hidden></button>
      </dl>
    `;
    document.dispatchEvent(new Event("DOMContentLoaded"));
    const button = document.querySelector(".catalog-tag");
    button.click();

    expect(button.getAttribute("aria-pressed")).toBe("true");
  });
});
