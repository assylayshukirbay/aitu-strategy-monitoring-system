const toggle = document.querySelector("#nav-toggle");
toggle?.addEventListener("click", () => {
  const mobile = matchMedia("(max-width: 940px)").matches;
  const changed = document.body.classList.toggle(mobile ? "open" : "collapsed");
  toggle.setAttribute("aria-expanded", mobile ? changed : !changed);
});
document
  .querySelector("#shade")
  ?.addEventListener("click", () => document.body.classList.remove("open"));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") document.body.classList.remove("open");
});
document.querySelectorAll("[data-auto]").forEach((field) => {
  field.addEventListener("change", () => field.form.requestSubmit());
});
document
  .querySelector("#sso")
  ?.addEventListener("click", () =>
    document.querySelector("dialog").showModal(),
  );
document.querySelector("#peek")?.addEventListener("click", (e) => {
  const field = document.querySelector("#password");
  const show = field.type === "password";
  field.type = show ? "text" : "password";
  e.currentTarget.setAttribute("aria-pressed", String(show));
});
document
  .querySelectorAll("[data-print]")
  .forEach((btn) => btn.addEventListener("click", () => window.print()));

const account = document.querySelector(".account");
if (account) {
  document.addEventListener("click", (event) => {
    if (!account.contains(event.target)) account.open = false;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") account.open = false;
  });
}
