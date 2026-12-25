import { placeBoxes } from "./jobs";
import { setupTagFilter } from "./tag-filter";

function setupCatalog() {
  setupTagFilter({ onRender: placeBoxes });
}

document.addEventListener("DOMContentLoaded", setupCatalog);
