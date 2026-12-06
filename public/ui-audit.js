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

  if (window.MotoSettingsRedesign) return;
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
  }, true);
  document.addEventListener("focusin", event => {
    if (active && shell.open && !panel.contains(event.target)) closer.focus({preventScroll: true});
  });
})();

(() => {
  // Use the browser's top layer: the fixed navigation and table scroll area
  // cannot cover these actions, including in Safari's Home Screen window.
  const histories = [...document.querySelectorAll("#hist,#histI")];
  const selector = ":is(.expense-row-menu,.journey-row-menu) > summary";
  const sheet = document.createElement("dialog");
  if (!sheet.showModal) return;
  sheet.id = "row-action-sheet";
  sheet.setAttribute("aria-labelledby", "row-action-title");
  sheet.innerHTML = '<h2 id="row-action-title"></h2><div class="row-action-list"></div><button type="button" class="sec row-action-cancel">Cerrar</button>';
  document.body.append(sheet);
  const title = sheet.querySelector("h2"), list = sheet.querySelector(".row-action-list");
  const close = sheet.querySelector(".row-action-cancel");
  let origin = null, history = null, armed = null;
  const visible = node => node?.isConnected && node.getClientRects().length;
  function restoreFocus() {
    const fallback = history?.querySelector(selector) ||
      history?.closest("section")?.querySelector('[data-work-switch="history"]');
    const target = [origin, fallback, fallback?.closest("section")?.querySelector('[data-work-switch="register"]')].find(visible);
    if (!document.querySelector("dialog[open]")) target?.focus({preventScroll:true});
  }
  function dismiss(restore = true) {
    if (!sheet.open) return;
    sheet.close();
    armed?.cancelDeleteConfirmation?.();
    armed = null;
    origin?.setAttribute("aria-expanded", "false");
    if (restore) restoreFocus();
    origin = history = null;
    list.replaceChildren();
  }
  const syncButtons = () => {
    for (const summary of histories.flatMap(node => [...node.querySelectorAll(selector)])) {
      summary.setAttribute("role", "button");
      summary.setAttribute("aria-haspopup", "dialog");
      summary.setAttribute("aria-expanded", String(summary === origin && sheet.open));
    }
  };
  // "¿Seguro?" is already handled by the original expense button. Mirror its
  // text while open, including when the confirmation expires.
  new MutationObserver(() => {
    if (sheet.open && !visible(origin)) dismiss();
    syncButtons();
  }).observe(document.querySelector("main") || document.body, {childList:true, subtree:true});
  syncButtons();
  for (const area of histories) {
    area.addEventListener("click", event => {
      const summary = event.target.closest(selector);
      if (!summary) return;
      event.preventDefault();
      if (sheet.open) dismiss(false);
      history = area;
      origin = summary;
      title.textContent = summary.getAttribute("aria-label") || "Acciones";
      for (const source of summary.parentElement.querySelectorAll("button")) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "sec";
        if (source.dataset.a === "d") button.classList.add("row-action-danger");
        button.textContent = source.textContent;
        button.addEventListener("click", () => {
          if (!source.isConnected) { dismiss(); return; }
          if (area.id === "histI" || source.dataset.a === "e") {
            const focus = origin;
            dismiss();
            source.click();
            if (!visible(focus)) {
              const pane = area.closest("section");
              const target = source.dataset.a === "e"
                ?pane?.querySelector('[data-work-switch="register"]')
                :area.querySelector(selector) || pane?.querySelector('[data-work-switch="history"]');
              if (!document.querySelector("dialog[open]")) target?.focus({preventScroll:true});
            }
            return;
          }
          source.click();
          // The other actions either open their own confirmation, commit, or
          // cancel. Only keep this sheet open for the existing two-tap delete.
          if (source.dataset.c && source.isConnected) {
            armed = source;
            button.textContent = source.textContent;
            const reset = new MutationObserver(() => {
              button.textContent = source.textContent;
              if (!source.dataset.c || !button.isConnected) reset.disconnect();
            });
            reset.observe(source, {childList:true, subtree:true, characterData:true});
          } else dismiss();
        });
        list.append(button);
      }
      summary.focus({preventScroll:true});
      sheet.showModal();
      summary.setAttribute("aria-expanded", "true");
      close.focus({preventScroll:true});
    });
  }
  close.addEventListener("click", () => dismiss());
  sheet.addEventListener("cancel", event => { event.preventDefault(); dismiss(); });
  sheet.addEventListener("click", event => { if (event.target === sheet) {
    const box = sheet.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dismiss();
  }});
})();
