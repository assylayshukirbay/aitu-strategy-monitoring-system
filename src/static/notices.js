(() => {
  const bell = document.getElementById("notifications");
  if (!bell) return;
  const panel = bell.querySelector(".notice-panel");
  const count = bell.querySelector("#unread-count");
  let revision = 0;
  async function refresh() {
    const id = ++revision;
    try {
      const response = await fetch("/notifications/panel/", { cache: "no-store" });
      if (!response.ok || response.redirected || id !== revision) return;
      const template = document.createElement("template");
      template.innerHTML = await response.text();
      const total = template.content.querySelector("[data-unread]")?.dataset.unread;
      if (id !== revision || total === undefined) return;
      count.hidden = total === "0";
      count.textContent = Number(total) > 99 ? "99+" : total;
      if (!panel.contains(document.activeElement)) panel.replaceChildren(template.content);
    } catch {
      // Keep the server-rendered list and ordinary POST forms during outages.
    }
  }
  bell.addEventListener("toggle", () => {
    if (bell.open) refresh();
  });
  document.addEventListener("click", (e) => {
    if (!bell.contains(e.target)) bell.open = false;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && bell.open) {
      bell.open = false;
      bell.querySelector("summary").focus();
    }
  });
  panel.addEventListener("submit", async (e) => {
    if (!e.target.matches(".read-all") || location.pathname === "/notifications/") return;
    e.preventDefault();
    const form = e.target;
    try {
      const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
      if (!response.ok || new URL(response.url).pathname !== "/notifications/") {
        return form.submit();
      }
      bell.querySelector("summary").focus();
      await refresh();
    } catch {
      form.submit();
    }
  });
  window.setInterval(() => {
    if (!document.hidden && !bell.open) refresh();
  }, 30000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && !bell.open) refresh();
  });
})();
