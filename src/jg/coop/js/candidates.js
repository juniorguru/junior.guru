import { setupTooltips } from "./tooltip";

function setupCandidates() {
  setupTooltips(document.querySelectorAll(".candidates-badge[title]"));
}

document.addEventListener("DOMContentLoaded", setupCandidates);
