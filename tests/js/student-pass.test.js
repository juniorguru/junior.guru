import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  PREPARING_DURATION_MS,
  PREPARING_TEXT,
  getStudentPassEventName,
  setupStudentPasses,
} from "../../src/jg/coop/js/student-pass";

// Mirrors the markup of the form in student_pass.jinja
function renderStudentPass(id) {
  return `
    <div id="${id}" class="student-pass">
      <form class="student-pass-form" data-slug="engeto">
        <input class="student-pass-input" required maxlength="200">
        <input type="submit" value="Ověřit" class="student-pass-button">
      </form>
      <p class="student-pass-status" role="status" tabindex="-1">
        <span class="spinner-border" aria-hidden="true" hidden></span>
        <span class="student-pass-status-text"></span>
      </p>
      <div class="student-pass-ticket" hidden>
        <h4 class="student-pass-heading" tabindex="-1">Hotovo</h4>
        <a class="student-pass-ticket-button" href="#">Přidat se do klubu</a>
      </div>
    </div>
  `;
}

function getParts(id) {
  const container = document.getElementById(id);
  return {
    container,
    form: container.querySelector(".student-pass-form"),
    input: container.querySelector(".student-pass-input"),
    button: container.querySelector(".student-pass-button"),
    status: container.querySelector(".student-pass-status"),
    statusText: container.querySelector(".student-pass-status-text"),
    spinner: container.querySelector(".spinner-border"),
    ticket: container.querySelector(".student-pass-ticket"),
    ticketHeading: container.querySelector(
      ".student-pass-ticket .student-pass-heading",
    ),
  };
}

function submit(id, course = "Python Akademie") {
  const { input, button, form } = getParts(id);
  input.value = course;
  button.focus();
  form.dispatchEvent(new Event("submit", { cancelable: true }));
}

describe("student-pass.js", () => {
  describe("getStudentPassEventName()", () => {
    it("returns event with the slug", () => {
      expect(getStudentPassEventName("czechitas")).toBe(
        "student_pass_czechitas",
      );
    });

    it.each([undefined, ""])("returns generic event for slug %j", (slug) => {
      expect(getStudentPassEventName(slug)).toBe("student_pass");
    });
  });

  describe("setupStudentPasses()", () => {
    beforeEach(() => {
      vi.useFakeTimers();
      window.sa_event = vi.fn();
      document.body.innerHTML =
        renderStudentPass("top") + renderStudentPass("bottom");
      setupStudentPasses(document);
    });

    afterEach(() => {
      vi.useRealTimers();
      delete window.sa_event;
      document.body.innerHTML = "";
    });

    it("hides the form after submitting", () => {
      submit("top");

      expect(getParts("top").form.hidden).toBe(true);
    });

    it("shows the preparing text after submitting", () => {
      submit("top");

      expect(getParts("top").statusText.textContent).toBe(PREPARING_TEXT);
    });

    it("shows the spinner after submitting", () => {
      submit("top");

      expect(getParts("top").spinner.hidden).toBe(false);
    });

    it("keeps the status in the accessibility tree before submitting", () => {
      expect(getParts("top").status.hidden).toBe(false);
    });

    it("focuses the status after submitting", () => {
      submit("top");

      expect(document.activeElement).toBe(getParts("top").status);
    });

    it("keeps the ticket hidden while preparing", () => {
      submit("top");
      vi.advanceTimersByTime(PREPARING_DURATION_MS - 1);

      expect(getParts("top").ticket.hidden).toBe(true);
    });

    it("shows the ticket after the delay", () => {
      submit("top");
      vi.advanceTimersByTime(PREPARING_DURATION_MS);

      expect(getParts("top").ticket.hidden).toBe(false);
    });

    it("clears the status after the delay", () => {
      submit("top");
      vi.advanceTimersByTime(PREPARING_DURATION_MS);
      const { statusText, spinner } = getParts("top");

      expect([statusText.textContent, spinner.hidden]).toEqual(["", true]);
    });

    it("focuses the ticket heading after the delay", () => {
      submit("top");
      vi.advanceTimersByTime(PREPARING_DURATION_MS);

      expect(document.activeElement).toBe(getParts("top").ticketHeading);
    });

    it("sends the event with the course", () => {
      submit("top", "  Python Akademie  ");

      expect(window.sa_event).toHaveBeenCalledWith("student_pass_engeto", {
        course: "Python Akademie",
      });
    });

    it("switches the other form too", () => {
      submit("top");
      vi.advanceTimersByTime(PREPARING_DURATION_MS);
      const { form, ticket } = getParts("bottom");

      expect([form.hidden, ticket.hidden]).toEqual([true, false]);
    });

    it("focuses the ticket of the submitted form", () => {
      submit("bottom");
      vi.advanceTimersByTime(PREPARING_DURATION_MS);

      expect(document.activeElement).toBe(getParts("bottom").ticketHeading);
    });

    it("sends the event only once for both forms", () => {
      submit("top");
      submit("bottom");

      expect(window.sa_event).toHaveBeenCalledTimes(1);
    });
  });
});
