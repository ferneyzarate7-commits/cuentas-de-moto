const cacheKey = K + "_cloud";
let revision = 0, dirty = false, busy = false, conflict = false;
const statusText = text => { $("cst").textContent = text; };
function persist() {
  try {
    localStorage.setItem(cacheKey, JSON.stringify({ revision, dirty, data:S }));
    return true;
  } catch { return false; }
}
function displayData(data) {
  S = data; fix(); syncApps(); buildBud(); buildDay(); loadDay(); all(); loadPartQuote();
}
try {
  const cached = JSON.parse(localStorage.getItem(cacheKey));
  if (cached) {
    revision = cached.revision; dirty = cached.dirty; displayData(cached.data);
  } else dirty = Boolean(_raw);
} catch {}
$("today").textContent = new Intl.DateTimeFormat("es-CO",{weekday:"long",day:"numeric",month:"long"}).format(new Date());
const resolveButton = document.createElement("button");
resolveButton.className = "sec"; resolveButton.hidden = true;
resolveButton.textContent = "Revisar versiones";
$("cst").after(resolveButton);
function markConflict() {
  conflict = true; resolveButton.hidden = false;
  statusText("Hay cambios en dos dispositivos. Tu copia local está pendiente.");
}
resolveButton.onclick = async () => {
  try {
    const remote = await readAccount();
    const choice = prompt("Escribe NUBE para cargar la versión de tu cuenta o LOCAL para enviar la de este dispositivo. Primero puedes copiar tus registros en Ajustes.");
    if (!choice || !["NUBE","LOCAL"].includes(choice.trim().toUpperCase())) return;
    if (choice.trim().toUpperCase() === "NUBE" && remote.data) { displayData(remote.data); dirty=false; }
    revision=remote.version; conflict=false; resolveButton.hidden=true; persist(); synchronize();
  } catch { statusText("Sin conexión. Vuelve a intentar."); }
};
async function readAccount() {
  const response = await fetch("/api/cuentas",{cache:"no-store"});
  if (!response.ok) throw Error("read");
  return response.json();
}
function queueSave() {
  dirty = true; const cached = persist();
  statusText(cached ? "Cambios pendientes de sincronizar…" : "Guardando en la nube…");
  if(conflict) markConflict(); else synchronize();
}
async function synchronize() {
  if (busy || conflict) return;
  busy = true;
  try {
    if (!dirty) {
      const remote = await readAccount();
      if (dirty && revision !== remote.version) return markConflict();
      if (!dirty && remote.version !== revision && remote.data) displayData(remote.data);
      revision = remote.version; persist();
    }
    while (dirty) {
      const snapshot = JSON.stringify(S);
      const result = await fetch("/api/cuentas",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({version:revision,data:JSON.parse(snapshot)})});
      if(result.status === 409) return markConflict();
      if(!result.ok) throw Error("write");
      revision=(await result.json()).version;
      dirty = JSON.stringify(S) !== snapshot;
      persist();
    }
    statusText("✓ Sincronizado con tu cuenta");
  } catch {
    statusText(dirty ? (persist() ? "Guardado en este dispositivo · nube pendiente" : "Pendiente de guardar · mantén esta página abierta") : "Sin conexión con la nube");
  } finally { busy=false; }
}
window.addEventListener("online",synchronize);
window.addEventListener("focus",synchronize);
setInterval(()=>{if(dirty && !document.hidden) synchronize()},15000);
synchronize();
// Measure the rendered glyphs so the fit also respects the active system font.
function fitAmounts() {
  document.querySelectorAll(".sec-tab.on .tile .num, .sec-tab.on .big").forEach(el => {
    if (!el.clientWidth) return;
    el.style.removeProperty("--fit");
    el.removeAttribute("data-fit");
    const range = document.createRange();
    range.selectNodeContents(el);
    const width = range.getBoundingClientRect().width;
    if (width <= el.clientWidth) return;
    const size = parseFloat(getComputedStyle(el).fontSize);
    el.style.setProperty("--fit", Math.floor(size * (el.clientWidth - 1) / width) + "px");
    el.dataset.fit = "";
  });
}
let fitFrame;
function scheduleFit() {
  cancelAnimationFrame(fitFrame);
  fitFrame = requestAnimationFrame(fitAmounts);
}
new ResizeObserver(scheduleFit).observe(document.body);
new MutationObserver(scheduleFit).observe(document.body, {
  childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["class"]
});
document.fonts.ready.then(scheduleFit);
scheduleFit();
