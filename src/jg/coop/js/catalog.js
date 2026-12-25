import { setupTagFilter } from "./tag-filter";

function setupCatalog() {
  setupTagFilter({ onRender: placeBoxes });
}

/**
 * Moves boxes such as the club box after given numbers of visible regular items
 *
 * The server puts the boxes at the right positions, but filters hide items,
 * so the boxes would end up next to the top or the bottom of the list.
 * Each position is in the box's `data-catalog-box-position` attribute.
 * If there aren't enough visible regular items, the box goes at the end.
 */
export function placeBoxes() {
  const boxes = Array.from(
    document.querySelectorAll(".catalog-item.catalog-box"),
  );
  if (!boxes.length) return;

  const regularItems = Array.from(
    document.querySelectorAll(".catalog-item.tagged:not(.highlighted)"),
  ).filter((element) => !element.hidden);
  boxes
    .sort((a, b) => getBoxPosition(a) - getBoxPosition(b))
    .forEach((box) => {
      const anchor = regularItems[getBoxPosition(box) - 1];
      if (anchor) {
        anchor.after(box);
      } else {
        box.parentElement.append(box);
      }
    });
}

function getBoxPosition(box) {
  return Number(box.dataset.catalogBoxPosition);
}

document.addEventListener("DOMContentLoaded", setupCatalog);
