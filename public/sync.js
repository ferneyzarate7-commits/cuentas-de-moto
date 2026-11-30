const rootDataKey = K;
let cacheKey = K + "_cloud";
let revision = 0, dirty = false, busy = false, conflict = false, cloudUser = null;
const statusText = text => {
  const indicator = $("cst");
  const lower = text.toLowerCase();
  const state = text.includes("Sincronizado") ? "synced"
    : lower.includes("pendiente") ? "pending"
    : lower.includes("sin conexión") ? "offline"
    : lower.includes("guardando") ? "saving"
    : lower.includes("no se pudo") ? "error"
    : lower.includes("inicia sesión") || lower.includes("sincronizar.") ? "signed-out"
    : "info";
  const label = {
    synced: "Sincronizado",
    pending: "Pendiente",
    offline: "Sin conexión",
    saving: "Guardando",
    error: "Error",
    "signed-out": "Sin sesión",
    info: "Estado actualizado",
  }[state];
  indicator.textContent = "☁️ " + label;
  indicator.dataset.syncState = state;
  indicator.title = text;
  indicator.setAttribute("aria-label", "Estado de sincronización: " + text);
};
function persist() {
  try {
    localStorage.setItem(cacheKey, JSON.stringify({ revision, dirty, data:S }));
    return true;
  } catch { return false; }
}
function displayData(data) {
  if (data.clearedAt) clearLegacyCopies();
  S = data; fix(); syncApps(); buildBud(); buildDay(); loadDay(); all(); loadPartQuote();
}
if (portable) {
  try {
    const cached = JSON.parse(localStorage.getItem(cacheKey));
    if (cached) {
      $("export-full").disabled = false;
      revision = cached.revision; dirty = cached.dirty; displayData(cached.data);
    } else dirty = Boolean(_raw);
  } catch {}
}
$("today").textContent = fd(iso(new Date()));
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
  if (!cloudUser) throw Error("sign-in required");
  return MotoCloud.readAccount(cloudUser.id);
}
async function writeAccount(data) {
  if (!cloudUser) throw Error("sign-in required");
  return MotoCloud.writeAccount(cloudUser.id, revision, data);
}
function blankAccountData() {
  return {s:{galon:16500,kmgal:110,mant:130,fijos:0,dias:24,meta:1000},d:[],g:[]};
}
function activateCloudUser(user) {
  if (cloudUser?.id === user.id) return;
  cloudUser = user;
  K = rootDataKey + "_user_" + user.id;
  cacheKey = K + "_cloud";
  revision = 0; dirty = false; conflict = false; resolveButton.hidden = true;
  let cached = null;
  try { cached = JSON.parse(localStorage.getItem(cacheKey) || "null"); } catch {}
  if (cached?.data?.s) {
    revision = Number(cached.revision) || 0;
    dirty = Boolean(cached.dirty);
    displayData(cached.data);
  } else {
    S = blankAccountData();
    fix(); syncApps(); buildBud(); buildDay(); loadDay(); all(); loadPartQuote();
  }
}
function setAccountUI(user) {
  const accountToggle = $("cloud-account-toggle");
  const status = $("cloud-login-status");
  const heading = $("cloud-login-heading");
  const signOutButton = $("cloud-sign-out");
  const loggedIn = Boolean(user?.id);
  const name = user?.user_metadata?.full_name || user?.user_metadata?.name || user?.email || "Cuenta activa";
  const picture = user?.user_metadata?.avatar_url || user?.user_metadata?.picture || user?.user_metadata?.avatar || "";
  for (const id of ["cloud-email", "cloud-password", "cloud-login-button", "cloud-sign-up"]) {
    const field = $(id);
    const label = id === "cloud-email" ? document.querySelector('label[for="cloud-email"]')
      : id === "cloud-password" ? document.querySelector('label[for="cloud-password"]') : null;
    field.hidden = loggedIn;
    if (label) label.hidden = loggedIn;
  }
  heading.textContent = loggedIn ? "Tu cuenta" : "Accede a tu cuenta";
  status.textContent = loggedIn
    ? "Sesión activa para " + name + "."
    : "Inicia sesión o crea una cuenta para sincronizar tus datos. Cada cuenta conserva su propia información.";
  signOutButton.hidden = !loggedIn;
  accountToggle.replaceChildren();
  if (loggedIn && picture) {
    const image = document.createElement("img");
    image.src = picture;
    image.alt = "";
    image.referrerPolicy = "no-referrer";
    image.onerror = () => { image.remove(); accountToggle.textContent = (name.trim()[0] || "👤").toUpperCase(); };
    accountToggle.append(image);
  } else {
    const mark = document.createElement("span");
    mark.textContent = loggedIn ? (name.trim()[0] || "👤").toUpperCase() : "👤";
    mark.setAttribute("aria-hidden", "true");
    accountToggle.append(mark);
  }
  accountToggle.title = loggedIn ? "Cuenta de " + (user.email || name) : "Iniciar sesión";
  accountToggle.setAttribute("aria-label", loggedIn ? "Cuenta de " + (user.email || name) : "Iniciar sesión");
}
function setupCloudLogin() {
  if (portable) {
    const panel = $("cloud-login");
    const heading = $("cloud-login-heading");
    const status = $("cloud-login-status");
    const accountToggle = $("cloud-account-toggle");
    const transfer = document.createElement("div");
    transfer.className = "preview-profile-tools";
    transfer.innerHTML = '<p class="mute">Esta copia guarda los datos solo en este navegador. Para verlos en el iPhone, lleva una copia y restáurala allí; no se sincronizan automáticamente.</p><button type="button" class="sec" id="preview-export">Descargar copia con mis datos</button><p class="mute">También puedes abrir Ajustes → Copia de seguridad → Más opciones → Copiar mis datos y pegar ese respaldo en el iPhone, en el mismo campo de restauración.</p>';
    heading.textContent = "Copia provisional";
    status.textContent = "Datos locales · sin sesión ni sincronización.";
    panel.querySelectorAll("#cloud-email, #cloud-password, #cloud-login-button, #cloud-sign-up, #cloud-sign-out, #profile-moto").forEach(field => {
      const label = field.id === "cloud-email" ? document.querySelector('label[for="cloud-email"]')
        : field.id === "cloud-password" ? document.querySelector('label[for="cloud-password"]') : null;
      field.hidden = true;
      if (label) label.hidden = true;
    });
    panel.append(transfer);
    $("preview-export").onclick = () => $("export-full").click();
    accountToggle.setAttribute("aria-expanded", "false");
    accountToggle.title = "Copia provisional";
    accountToggle.setAttribute("aria-label", "Abrir perfil de la copia provisional");
    accountToggle.onclick = () => {
      panel.hidden = !panel.hidden;
      accountToggle.setAttribute("aria-expanded", String(!panel.hidden));
      if (!panel.hidden) panel.scrollIntoView({block:"nearest", behavior:"smooth"});
    };
    return;
  }
  const panel = $("cloud-login");
  const email = $("cloud-email");
  const password = $("cloud-password");
  const status = $("cloud-login-status");
  const loginButton = $("cloud-login-button");
  const signUpButton = $("cloud-sign-up");
  const signOutButton = $("cloud-sign-out");
  const accountToggle = $("cloud-account-toggle");
  panel.hidden = true;
  statusText("Inicia sesión o crea una cuenta para sincronizar.");
  email.value = localStorage.getItem("moto_cloud_email") || "";
  accountToggle.onclick = () => {
    panel.hidden = !panel.hidden;
    accountToggle.setAttribute("aria-expanded", String(!panel.hidden));
  };
  loginButton.onclick = async () => {
    const address = email.value.trim().toLowerCase();
    if (!address || !password.value) { status.textContent = "Escribe tu correo y contraseña."; return; }
    loginButton.disabled = true; signUpButton.disabled = true;
    try {
      const user = await MotoCloud.signIn(address, password.value);
      localStorage.setItem("moto_cloud_email", address);
      activateCloudUser(user);
      setAccountUI(user);
      password.value = "";
      synchronize();
    } catch (error) {
      status.textContent = error.message || "No se pudo iniciar sesión.";
    } finally { loginButton.disabled = false; signUpButton.disabled = false; }
  };
  signUpButton.onclick = async () => {
    const address = email.value.trim().toLowerCase();
    if (!address || password.value.length < 8) { status.textContent = "Escribe tu correo y una contraseña de al menos 8 caracteres."; return; }
    loginButton.disabled = true; signUpButton.disabled = true;
    try {
      const result = await MotoCloud.signUp(address, password.value);
      localStorage.setItem("moto_cloud_email", address);
      password.value = "";
      if (result.needsConfirmation) {
        status.textContent = "Cuenta creada. Revisa tu correo para confirmar la dirección y luego inicia sesión.";
      } else {
        activateCloudUser(result.user);
        setAccountUI(result.user);
        synchronize();
      }
    } catch (error) {
      status.textContent = error.message || "No se pudo crear la cuenta.";
    } finally { loginButton.disabled = false; signUpButton.disabled = false; }
  };
  signOutButton.onclick = () => {
    MotoCloud.signOut();
    cloudUser = null;
    K = rootDataKey;
    cacheKey = K + "_cloud";
    revision = 0; dirty = false; conflict = false; resolveButton.hidden = true;
    S = blankAccountData();
    fix(); syncApps(); buildBud(); buildDay(); loadDay(); all(); loadPartQuote();
    setAccountUI(null);
    status.textContent = "Sesión cerrada.";
  };
  MotoCloud.currentUser().then(user => {
    if (user) {
      activateCloudUser(user);
      setAccountUI(user);
      synchronize();
    }
  }).catch(() => { status.textContent = "El enlace de acceso no es válido. Inicia sesión de nuevo."; });
}
function queueSave() {
  dirty = true; const cached = persist();
  if (portable) { statusText(cached ? "Guardado en este dispositivo" : "No se pudo guardar en este dispositivo"); return; }
  statusText(cached ? "Cambios pendientes de sincronizar…" : "Guardando en la nube…");
  if(conflict) markConflict(); else synchronize();
}
async function synchronize() {
  if (portable) { statusText("Archivo local · sin sincronización"); return; }
  if (!cloudUser) { statusText("Inicia sesión o crea una cuenta para sincronizar."); return; }
  if (busy || conflict) return;
  busy = true;
  try {
    if (!dirty) {
      const remote = await readAccount();
      if (dirty && revision !== remote.version) return markConflict();
      if (!dirty && !remote.data) {
        let legacy = null;
        try { legacy = JSON.parse(localStorage.getItem(rootDataKey) || "null"); } catch {}
        const hasLegacyRecords = Boolean(legacy?.s && Array.isArray(legacy.d) && Array.isArray(legacy.g) &&
          (legacy.d.length || legacy.g.length || legacy.m?.length || legacy.t?.length ||
           legacy.b?.e?.length || legacy.b?.credits?.length || legacy.mo && Object.keys(legacy.mo).length));
        if (hasLegacyRecords) {
          displayData(legacy);
          dirty = true;
        }
      }
      if (!dirty && remote.version !== revision && remote.data) displayData(remote.data);
      revision = remote.version; persist();
    }
    while (dirty) {
      const snapshot = JSON.stringify(S);
      const result = await writeAccount(JSON.parse(snapshot));
      if (!result) return markConflict();
      revision = result.version;
      dirty = JSON.stringify(S) !== snapshot;
      persist();
    }
    $("export-full").disabled = false;
    statusText("✓ Sincronizado con tu cuenta");
  } catch {
    statusText(dirty ? (persist() ? "Guardado en este dispositivo · nube pendiente" : "Pendiente de guardar · mantén esta página abierta") : "Sin conexión con la nube");
  } finally { busy=false; }
}
window.addEventListener("online",synchronize);
window.addEventListener("focus",synchronize);
setInterval(()=>{if(dirty && !document.hidden) synchronize()},15000);
setupCloudLogin();
if (portable) synchronize();
// Measure the rendered glyphs so the fit also respects the active system font.
const measureText = document.createElement("canvas").getContext("2d");
function fitAmounts() {
  document.querySelectorAll(".sec-tab.on select, .sec-tab.on input[inputmode=decimal], .sec-tab.on input[inputmode=numeric], .sec-tab.on input[data-pesos]").forEach(el => {
    if (!el.clientWidth) return;
    el.removeAttribute("data-fit");
    const style = getComputedStyle(el);
    measureText.font = style.fontWeight + " " + style.fontSize + " " + style.fontFamily;
    const width = measureText.measureText(el.selectedOptions?.[0]?.text || el.value || "").width;
    const space = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - 2;
    if (width > space && space > 0) {
      el.style.setProperty("--fit", Math.floor(parseFloat(style.fontSize) * space / width) + "px");
      el.dataset.fit = "";
    }
  });
  const elements = [...document.querySelectorAll(
    ".sec-tab.on .tile .num, .sec-tab.on .big, .sec-tab.on .kv b, .sec-tab.on .expense-amount, .sec-tab.on .vehicle-field strong, .sec-tab.on .close-totals output, #t-ini.on #wallet-summary b"
  )].filter(el => el.clientWidth);
  const sizes = elements.map(el => {
    el.removeAttribute("data-fit");
    el.style.removeProperty("--fit");
    const style = getComputedStyle(el);
    const available = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    const preferred = parseFloat(style.fontSize);
    const range = document.createRange();
    range.selectNodeContents(el);
    const widestLine = () => Math.max(0, ...Array.from(range.getClientRects(), rect => rect.width));
    let size = preferred;
    if (widestLine() > available) {
      size = Math.max(1, Math.floor(preferred * (available - 1) / widestLine()));
      el.style.setProperty("--fit", size + "px");
      el.dataset.fit = "";
      while (widestLine() > available && size > 1) {
        size--;
        el.style.setProperty("--fit", size + "px");
      }
    }
    return {el, size};
  });
  const balances = sizes.filter(({el}) => el.closest(".balance-equation"));
  const balanceSize = Math.min(...balances.map(({size}) => size));
  for (const {el} of balances) {
    el.style.setProperty("--fit", balanceSize + "px");
    el.dataset.fit = "";
  }
}
let fitFrame;
function scheduleFit() {
  cancelAnimationFrame(fitFrame);
  fitFrame = requestAnimationFrame(fitAmounts);
}
document.addEventListener("input", scheduleFit);
document.addEventListener("toggle", scheduleFit, true);
document.addEventListener("change", scheduleFit);
new ResizeObserver(scheduleFit).observe(document.body);
new MutationObserver(scheduleFit).observe(document.body, {
  childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["class"]
});
document.fonts.ready.then(scheduleFit);
scheduleFit();

function clearLegacyCopies() {
  localStorage.removeItem(K);
  localStorage.removeItem(K + "_bak");
}
const resetPanel=$("reset-confirmation"), resetWord=$("reset-word"), confirmReset=$("reset-confirm");
const resetDescriptions={
  activity:"Borrarás las jornadas, ingresos y gastos de moto y personales. Conservarás saldos, presupuesto, pagos marcados y ficha de la moto.",
  vehicle:"Borrarás la ficha, documentos, obligaciones, mantenimientos y repuestos. Conservarás los movimientos y saldos.",
  all:"Borrarás todos los movimientos, saldos, presupuestos, datos de la moto y ajustes."
};
$("reset-scope").onchange=()=>{
  resetPanel.hidden=true;
  resetWord.value="";
  confirmReset.disabled=true;
  $("reset-result").textContent="";
};
function resetSnapshot(scope,current){
  const clearedAt=Date.now();
  const zero={soat:0,tec:0,imp:0,seg:0};
  if(scope==="all") return {s:{},d:[],g:[],p27:zero,clearedAt};
  if(scope==="activity") return {...current,d:[],g:[],k:{},x:{},b:{...current.b,e:[]}};
  if(scope!=="vehicle") throw Error("Selección inválida");
  const next={...current,clearedAt,mo:{},doc:{},ob:{...zero},p27:zero,m:[],t:[],iv:{},cx:[],pc:{},dp:{}};
  for(const key of Object.keys(next)) if(key.startsWith("vehicle")) delete next[key];
  next.b={...current.b,occurrenceMarks:(current.b?.occurrenceMarks||[]).filter(mark=>mark.kind!=="vehicle")};
  return next;
}
$("reset-data").onclick=()=>{
  $("reset-result").textContent="";
  const scope=$("reset-scope").value;
  $("reset-warning").textContent=resetDescriptions[scope]+" Se aplicará a "+(portable?"este archivo en este dispositivo.":"tu cuenta y sus dispositivos sincronizados.");
  resetWord.value="";
  confirmReset.disabled=true;
  resetPanel.hidden=false;
  resetWord.focus();
};
resetWord.oninput=()=>{confirmReset.disabled=resetWord.value.trim().toUpperCase()!=="BORRAR";};
$("reset-cancel").onclick=()=>{
  resetPanel.hidden=true;
  resetWord.value="";
  confirmReset.disabled=true;
  $("reset-data").focus();
};
confirmReset.onclick = async () => {
  if(resetPanel.hidden || resetWord.value.trim().toUpperCase()!=="BORRAR") return;
  const result = $("reset-result");
  if (busy || conflict) {
    result.textContent = conflict ? "Revisa las versiones antes de limpiar los datos." : "Espera a que termine la sincronización.";
    return;
  }
  const empty = resetSnapshot($("reset-scope").value,S);
  busy = true;
  document.body.inert = true;
  try {
    if (!portable) {
      const saved = await writeAccount(empty);
      if (!saved) { markConflict(); result.textContent = "Revisa las versiones antes de limpiar los datos."; return; }
      revision = saved.version;
    }
    S = empty;
    dirty = false;
    localStorage.removeItem(cacheKey);
    clearLegacyCopies();
    if (!persist()) throw Error("storage");
    location.reload();
  } catch {
    result.textContent = "No se pudo confirmar la limpieza. Revisa la conexión y el almacenamiento del navegador.";
  } finally {
    busy = false;
    document.body.inert = false;
  }
};

async function downloadPortable(includeData) {
  const json = includeData ? JSON.stringify(S).replace(/</g, "\\u003c") : "null";
  try {
    const response = await fetch("/cuentas-portatil.html", {cache:"no-store"});
    if (!response.ok) throw Error("template");
    const template = await response.text();
    const placeholder = '<script id="portable-data" type="application/json">null</script>';
    if (!template.includes(placeholder) || !template.includes('<html lang="es" data-portable>')) throw Error("template");
    const html = template.replace('<html lang="es" data-portable>', () => '<html lang="es" data-portable="' + crypto.randomUUID() + '">')
      .replace(placeholder, () => '<script id="portable-data" type="application/json">' + json + '</script>');
    const link = document.createElement("a");
    const url = URL.createObjectURL(new Blob([html], {type:"text/html;charset=utf-8"}));
    link.href = url;
    link.download = "Cuentas-de-moto-" + (includeData ? "con-datos-" + iso(new Date()) : "sin-datos") + ".html";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch { msg("No se pudo descargar el HTML. Revisa la conexión e inténtalo de nuevo."); }
}
$("export-full").onclick = () => downloadPortable(true);
$("export-empty").onclick = () => downloadPortable(false);
