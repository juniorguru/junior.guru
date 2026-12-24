import { setupTagFilter } from "./tag-filter";
import { setupTooltips } from "./tooltip";

function setupCandidates() {
  setupTagFilter("candidates");
  setupTooltips(document.querySelectorAll(".candidates-badge[title]"));
}

document.addEventListener("DOMContentLoaded", setupCandidates);
