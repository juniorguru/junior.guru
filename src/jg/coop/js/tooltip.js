const ARROW_HEIGHT = 6; // px, roughly --arrow-height in tooltip.css

export function getTooltipPosition(rect, tooltip, viewport) {
  const center = rect.left + rect.width / 2;
  const left = Math.max(
    0,
    Math.min(center - tooltip.width / 2, viewport.width - tooltip.width),
  );
  const below = rect.top + rect.height + ARROW_HEIGHT;
  const above = rect.top - ARROW_HEIGHT - tooltip.height;
  const isAbove = below + tooltip.height > viewport.height && above >= 0;
  return { left, top: isAbove ? above : below, arrow: center - left, isAbove };
}

export function setupTooltips(elements) {
  // Browsers without popovers show the title attribute on their own
  if (!elements.length || !("popover" in HTMLElement.prototype)) {
    return;
  }

  const tooltip = document.createElement("div");
  tooltip.id = "tooltip";
  tooltip.className = "tooltip";
  tooltip.role = "tooltip";
  tooltip.setAttribute("popover", "manual");
  document.body.append(tooltip);

  let current = null;

  function show(element, text) {
    hide();
    current = element;
    tooltip.textContent = text;
    element.setAttribute("aria-describedby", tooltip.id);
    tooltip.showPopover();

    const { left, top, arrow, isAbove } = getTooltipPosition(
      element.getBoundingClientRect(),
      tooltip.getBoundingClientRect(),
      {
        width: document.documentElement.clientWidth,
        height: document.documentElement.clientHeight,
      },
    );
    tooltip.classList.toggle("above", isAbove);
    tooltip.style.left = `${left + window.scrollX}px`;
    tooltip.style.top = `${top + window.scrollY}px`;
    tooltip.style.setProperty("--arrow-left", `${arrow}px`);
  }

  function hide() {
    if (current) {
      current.removeAttribute("aria-describedby");
      current = null;
      tooltip.hidePopover();
    }
  }

  elements.forEach((element) => {
    const text = element.title;
    element.removeAttribute("title");

    ["mouseenter", "focus"].forEach((type) =>
      element.addEventListener(type, () => show(element, text)),
    );
    element.addEventListener("mouseleave", () => {
      if (current === element && document.activeElement !== element) {
        hide();
      }
    });
    element.addEventListener("blur", () => {
      if (current === element) {
        hide();
      }
    });
  });

  window.addEventListener("resize", hide);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      hide();
    }
  });
}
