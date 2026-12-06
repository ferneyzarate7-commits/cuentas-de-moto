(() => {
  "use strict";
  const icons = {
  "x": "<path d=\"m6 6 12 12M18 6 6 18\"/>",
  "chev": "<path d=\"m9 18 6-6-6-6\"/>",
  "back": "<path d=\"m15 18-6-6 6-6\"/>",
  "wrench": "<path d=\"M14.7 6.3a4.4 4.4 0 0 0-5.8 5.8l-5.6 5.6a2 2 0 0 0 2.8 2.8l5.6-5.6a4.4 4.4 0 0 0 5.8-5.8l-2.5 2.5-2.7-2.7z\"/>",
  "shield": "<path d=\"M12 22s7-3.5 7-10V5l-7-3-7 3v7c0 6.5 7 10 7 10Z\"/><path d=\"m9 12 2 2 4-4\"/>",
  "card": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"3\"/><circle cx=\"8\" cy=\"11\" r=\"2\"/><path d=\"M5 16c.7-2 5.3-2 6 0m3-6h4m-4 4h4\"/>",
  "calendar": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"3\"/><path d=\"M8 3v4m8-4v4M3 10h18m-12 5h2m3 0h2\"/>",
  "bolt": "<path d=\"m13 2-9 12h7l-1 8 10-12h-7z\"/>",
  "plus": "<path d=\"M12 5v14M5 12h14\"/>",
  "edit": "<path d=\"m4 17 12-12 3 3L7 20H4zm10-10 3 3\"/>",
  "layers": "<path d=\"m12 3 9 5-9 5-9-5zm-9 9 9 5 9-5M3 16l9 5 9-5\"/>",
  "disk": "<rect x=\"4\" y=\"4\" width=\"16\" height=\"16\" rx=\"3\"/><path d=\"M8 4v6h8V4M8 20v-5h8v5\"/>",
  "trash": "<path d=\"M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13m-8 3v7m4-7v7\"/>",
  "coin": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M15 9h-4a1.5 1.5 0 1 0 0 3h2a1.5 1.5 0 1 1 0 3H9m3-8v10\"/>",
  "trend": "<path d=\"M3 20h18M4 15l5-5 4 3 7-8m-4 0h4v4\"/>",
  "clock": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/>",
  "down": "<path d=\"M12 3v12m-4-4 4 4 4-4M4 15v5h16v-5\"/>",
  "globe": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M3 12h18m-9-9c4.4 5 4.4 13 0 18m0-18c-4.4 5-4.4 13 0 18\"/>",
  "file": "<path d=\"M6 3h8l4 4v14H6zm8 0v5h4M9 12h6m-6 4h6\"/>"
};
  let toastTimer;
  // Keep keyboard focus in a visible redesigned sheet instead of the browser toolbar.
  document.addEventListener("keydown",event=>{
    if(event.key!=="Tab" || event.defaultPrevented) return;
    const active = document.activeElement?.closest("dialog[open]");
    if(!active?.matches(".d-shell")) return;
    const items=[...active.querySelectorAll("a[href],button,input,select,textarea,summary,[tabindex]")]
      .filter(node=>node.tabIndex>=0 && !node.matches(":disabled,input[type=hidden]") &&
        !node.closest("[hidden],[inert]") && node.getClientRects().length &&
        getComputedStyle(node).visibility!=="hidden" &&
        [...active.querySelectorAll("details:not([open])")].every(details=>
          !details.contains(node) || details.querySelector(":scope > summary")?.contains(node)));
    if(!items.length) return;
    const focus=document.activeElement, first=items[0], last=items.at(-1);
    if(!items.includes(focus) || (event.shiftKey?focus===first:focus===last)){
      event.preventDefault();
      (event.shiftKey?last:first).focus();
    }
  });
  window.MotoPanelDesign = {
    icon(name, className="d-icon") {
      const safeClass = /^[a-z0-9_ -]+$/i.test(className) ? className : "d-icon";
      return '<svg class="'+safeClass+'" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'+
        (Object.hasOwn(icons,name) ? icons[name] : "")+'</svg>';
    },
    status(text) {
      const shell = [...document.querySelectorAll("dialog.d-shell[open]")].at(-1);
      if (!shell) return;
      for (const previous of document.querySelectorAll(".d-toast")) previous.remove();
      const toast = document.createElement("div");
      toast.className = "d-toast";
      toast.setAttribute("role","status");
      shell.append(toast);
      requestAnimationFrame(() => { if(toast.isConnected) toast.textContent = text; });
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toast.remove(), 3000);
    }
  };
})();
