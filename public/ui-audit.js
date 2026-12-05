(() => {
  const groups = {};
  for (const id of ["reg", "gas"]) {
    const section = document.getElementById("t-" + id);
    const switcher = section?.querySelector(".work-toggle");
    if (!switcher) continue;
    const buttons = [...switcher.querySelectorAll("[data-work-switch]")];
    const panels = [...section.querySelectorAll("[data-work-pane]")];
    const select = name => {
      const pane = name === "history" ? "history" : "register";
      for (const button of buttons) {
        const selected = button.dataset.workSwitch === pane;
        button.setAttribute("aria-pressed", String(selected));
        button.classList.toggle("sec", !selected);
      }
      for (const panel of panels) panel.hidden = panel.dataset.workPane !== pane;
    };
    switcher.addEventListener("click", event => {
      const button = event.target.closest("[data-work-switch]");
      if (button) select(button.dataset.workSwitch);
    });
    groups[id] = select;
    select("register");
  }
  window.MotoTabs = { select: (section, mode) => groups[section]?.(mode) };
  const nav = document.querySelector('nav[aria-label="Navegación principal"]');
  const syncNav = () => {
    for (const button of nav?.querySelectorAll("[data-t]") || []) {
      if (button.classList.contains("on")) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
  };
  if (nav) new MutationObserver(syncNav).observe(nav, {subtree: true, attributes: true, attributeFilter: ["class"]});
  syncNav();

  const shell = document.getElementById("settings-menu");
  const panel = document.getElementById("t-set");
  const trigger = shell?.querySelector(":scope > summary");
  const closer = document.getElementById("settings-close");
  if (!shell || !panel || !trigger || !closer) return;
  const topLevel = [...document.body.children].filter(node => !["SCRIPT", "STYLE", "LINK", "HEADER"].includes(node.tagName));
  const header = shell.closest("header");
  const upper = [...(header?.querySelector(".mast-title") ? [header.querySelector(".mast-title")] : []),
    ...[...(shell.parentElement?.children || [])].filter(node => node !== shell)];
  const inerted = new Set();
  let opener = null, active = false;
  function syncSheet() {
    trigger.setAttribute("aria-expanded", String(shell.open));
    if (shell.open && !active) {
      active = true;
      const focus = document.activeElement;
      opener = focus instanceof HTMLElement && focus !== document.body && !panel.contains(focus) ? focus : trigger;
      for (const node of [...topLevel, ...upper]) {
        if (!node.inert) { node.inert = true; inerted.add(node); }
      }
      closer.focus({preventScroll: true});
    } else if (!shell.open && active) {
      active = false;
      for (const node of inerted) node.inert = false;
      inerted.clear();
      (opener?.isConnected && opener.getClientRects().length ? opener : trigger).focus({preventScroll: true});
      opener = null;
    }
  }
  shell.addEventListener("toggle", syncSheet);
  const visibleThroughDetails = node => {
    for (let closed = node.closest("details:not([open])"); closed && panel.contains(closed); closed = closed.parentElement?.closest("details:not([open])")) {
      if (!closed.querySelector(":scope > summary")?.contains(node)) return false;
    }
    return true;
  };
  const focusable = () => [...panel.querySelectorAll("button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, a[href], [tabindex='0']")]
    .filter(node => node.tabIndex >= 0 && node.getClientRects().length && !node.closest("[hidden],[inert]") && visibleThroughDetails(node));
  document.addEventListener("keydown", event => {
    if (shell.open) {
      if (event.key === "Escape") { event.preventDefault(); shell.open = false; syncSheet(); return; }
      if (event.key !== "Tab") return;
      const elements = focusable();
      const target = document.activeElement;
      const first = elements[0], last = elements[elements.length-1];
      if (!elements.includes(target) || (event.shiftKey ? target === first : target === last)) {
        event.preventDefault();
        (event.shiftKey ? last || closer : first || closer).focus();
      }
      return;
    }
    if (event.key === "Escape") {
      const menu = document.activeElement?.closest(".journey-row-menu[open],.expense-row-menu[open]");
      if (menu) { menu.open = false; menu.querySelector("summary")?.focus(); }
    }
  }, true);
  document.addEventListener("focusin", event => {
    if (active && shell.open && !panel.contains(event.target)) closer.focus({preventScroll: true});
  });
  document.addEventListener("click", event => {
    document.querySelectorAll(".journey-row-menu[open],.expense-row-menu[open]").forEach(menu => {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
})();
