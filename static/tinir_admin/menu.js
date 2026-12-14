(() => {
  const menu = document.getElementById("tn-menu");
  if (!menu) return;
  const toggle = document.getElementById("tn-toggle");
  const close = document.getElementById("tn-close");
  const shade = document.getElementById("tn-shade");
  const mobile = window.matchMedia("(max-width: 900px)");
  const background = document.querySelectorAll(".tn-top, #main, #footer, .skip-to-content-link");
  const preference = "tinir.admin.menu";
  let collapsed = false;
  try {
    collapsed = localStorage.getItem(preference) === "closed";
  } catch { /* Storage is optional. */ }

  function display(open) {
    const modal = open && mobile.matches;
    menu.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Recolher menu" : "Abrir menu");
    shade.hidden = !modal;
    document.documentElement.classList.toggle("tn-modal", modal);
    for (const element of background) element.inert = modal;
    if (modal) {
      menu.setAttribute("role", "dialog");
      menu.setAttribute("aria-modal", "true");
      close.focus();
    } else {
      menu.removeAttribute("role");
      menu.removeAttribute("aria-modal");
    }
    if (open) menu.querySelector("[aria-current]")?.scrollIntoView({block: "nearest"});
  }

  function dismiss() {
    display(false);
    toggle.focus();
  }

  toggle.addEventListener("click", () => {
    if (!mobile.matches) {
      collapsed = !menu.hidden;
      try {
        localStorage.setItem(preference, collapsed ? "closed" : "open");
      } catch { /* Retain the preference only on this page. */ }
    }
    display(menu.hidden);
  });
  close.addEventListener("click", dismiss);
  shade.addEventListener("click", dismiss);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !shade.hidden) dismiss();
  });

  const sync = () => display(!mobile.matches && !collapsed);
  mobile.addEventListener("change", sync);
  window.addEventListener("pageshow", event => {
    if (event.persisted) sync();
  });
  document.documentElement.classList.add("tn-ready");
  sync();

  const search = menu.querySelector('input[type="search"]');
  if (!search) return;
  search.parentElement.hidden = false;
  const groups = menu.querySelectorAll("details");
  const normalize = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  search.addEventListener("input", () => {
    const query = normalize(search.value);
    let matches = 0;
    for (const group of groups) {
      if (query && !group.hasAttribute("data-before")) group.dataset.before = group.open;
      if (!query && group.hasAttribute("data-before")) {
        group.open = group.dataset.before === "true";
        delete group.dataset.before;
      }
      const entireGroup = normalize(group.querySelector("summary").textContent).includes(query);
      for (const row of group.querySelectorAll(".tn-row")) {
        row.hidden = !entireGroup && !normalize(row.textContent).includes(query);
      }
      group.hidden = !group.querySelector(".tn-row:not([hidden])");
      if (!group.hidden) {
        matches++;
        if (query) group.open = true;
      }
    }
    menu.querySelector(".tn-empty").hidden = matches > 0;
  });
})();
