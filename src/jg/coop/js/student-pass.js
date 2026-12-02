export const PREPARING_DURATION_MS = 4000;

export const PREPARING_TEXT = "Připravuji kód…";

/**
 * Sets up all student pass forms within the given root
 *
 * There can be more than one form on a page. Submitting any of them
 * fires the analytics event once and switches all of them to the code,
 * so that the other one can't be submitted again.
 */
export function setupStudentPasses(root) {
  const containers = Array.from(root.querySelectorAll(".student-pass")).filter(
    (container) => container.querySelector(".student-pass-form"),
  );
  let isSubmitted = false;

  containers.forEach((container) => {
    const form = container.querySelector(".student-pass-form");
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (isSubmitted) return;
      isSubmitted = true;

      const input = form.querySelector(".student-pass-input");
      window.sa_event?.(getStudentPassEventName(form.dataset.slug), {
        course: input.value.trim(),
      });

      containers.forEach(showPreparing);
      // Focus moves away from the submit button before the form gets hidden,
      // so that keyboard and screen reader users don't lose their place
      container.querySelector(".student-pass-status").focus();
      containers.forEach(hideForm);

      setTimeout(() => {
        containers.forEach(showTicket);
        container
          .querySelector(".student-pass-ticket .student-pass-heading")
          .focus();
      }, PREPARING_DURATION_MS);
    });
  });
}

function showPreparing(container) {
  container.classList.add("is-preparing");
  container.querySelector(".student-pass-status .spinner-border").hidden =
    false;
  container.querySelector(".student-pass-status-text").textContent =
    PREPARING_TEXT;
}

function hideForm(container) {
  container.querySelector(".student-pass-form").hidden = true;
}

function showTicket(container) {
  container.classList.remove("is-preparing");
  container.querySelector(".student-pass-status .spinner-border").hidden = true;
  container.querySelector(".student-pass-status-text").textContent = "";
  container.querySelector(".student-pass-ticket").hidden = false;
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

document.addEventListener("DOMContentLoaded", () =>
  setupStudentPasses(document),
);
