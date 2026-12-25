function setupJobs() {
  const subscribe = document.querySelector(".jobs-subscribe");
  subscribe?.addEventListener("click", () => {
    subscribe.hidden = true;
  });
}

document.addEventListener("DOMContentLoaded", setupJobs);
