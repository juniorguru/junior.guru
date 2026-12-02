const VERIFYING_DURATION_MS = 4000;

function setupStudentPass(container) {
  const form = container.querySelector(".student-pass-form");
  const input = form?.querySelector(".student-pass-input");
  if (!input) return;

  const verifying = container.querySelector(".student-pass-verifying");
  const ticket = container.querySelector(".student-pass-ticket");

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    window.sa_event?.(getStudentPassEventName(form.dataset.slug), {
      course: input.value.trim(),
    });
    form.hidden = true;
    verifying.hidden = false;
    setTimeout(() => {
      verifying.hidden = true;
      ticket.hidden = false;
      ticket.focus();
    }, VERIFYING_DURATION_MS);
  });
}

/**
 * Returns name of the Simple Analytics event to fire when someone claims a pass
 *
 * Event names work better than metadata in Simple Analytics, so the slug
 * of the course provider is part of the name.
 */
export function getStudentPassEventName(slug) {
  return slug ? `student_pass_${slug}` : "student_pass";
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".student-pass").forEach(setupStudentPass);
});
