const rootDataKey = K;
let cacheKey = K + "_cloud";
let cacheBaseline=storageGet(cacheKey);
const otherTabHint="Otra pestaña guardó cambios. Guarda un respaldo si tienes cambios pendientes y vuelve a abrir Mi Moto.";
const otherTabLockHint="Otra pestaña está usando la copia local. Ciérrala o vuelve a la otra pestaña para continuar.";
const canLockLocalWrites=!portable&&window.isSecureContext&&typeof navigator.locks?.request==="function";
let localWriteLease=null;
function cacheChanged(){return storageGet(cacheKey)!==cacheBaseline;}
function selectCache(key){
  releaseLocalWriteLease();
  cacheKey=key;cacheBaseline=storageGet(key);
  acquireLocalWriteLease();
}
function releaseLocalWriteLease(){
  const entry=localWriteLease;
  localWriteLease=null;
  if(!entry)return;
  if(entry.release)entry.release();
  else entry.request.abort();
}
function acquireLocalWriteLease(){
  if(!canLockLocalWrites||document.hidden||localWriteLease)return;
  const entry={key:cacheKey,request:new AbortController(),release:null};
  localWriteLease=entry;
  void navigator.locks.request("moto-cache:"+entry.key,{mode:"exclusive",signal:entry.request.signal},async()=>{
    if(localWriteLease!==entry)return;
    if(document.hidden){localWriteLease=null;return;}
    const held=new Promise(resolve=>{entry.release=resolve;});
    if(cacheChanged())statusText(otherTabHint,"conflict");
    else if(cloudUser)void synchronize();
    else if(lastStatusMessage===otherTabLockHint)localStatus(true,guestHasWork(S));
    await held;
  }).catch(error=>{
    if(localWriteLease!==entry)return;
    localWriteLease=null;
    if(error.name!=="AbortError")statusText("El navegador no permitió proteger la copia local. No se guardarán nuevos cambios hasta reabrir la app.","error");
  });
}
function cacheWriteBlock(){
  if(cacheChanged())return otherTabHint;
  if(canLockLocalWrites && (!localWriteLease?.release||localWriteLease.key!==cacheKey)){
    acquireLocalWriteLease();
    return otherTabLockHint;
  }
  return "";
}
function persistCache(value){
  // Both comparison and synchronous write happen under the Web Lock.
  // File/insecure legacy contexts still use the previous stale-copy guard.
  if(cacheWriteBlock()||!storageSet(cacheKey,value))return false;
  cacheBaseline=value;
  return true;
}
let revision = 0, dirty = false, busy = false, conflict = false, cloudUser = null;
let authGeneration = 0, localSaveFailed = false, cloudCopyConfirmed = false, lastStatusMessage = "";
function storageGet(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function storageSet(key, value) {
  try { localStorage.setItem(key,value); return true; } catch { return false; }
}
function storedJSON(key) {
  try { return JSON.parse(storageGet(key) || "null"); } catch { return null; }
}
function validStoredData(data) {
  return !!data?.s && Array.isArray(data.d) && Array.isArray(data.g);
}
function guestSnapshot() {
  const cache = storedJSON(rootDataKey + "_cloud");
  if (validStoredData(cache?.data)) return cache.data;
  const legacy = storedJSON(rootDataKey);
  return validStoredData(legacy) ? legacy : null;
}
function guestHasWork(data) {
  return validStoredData(data) && Boolean(data.ts || data.d.length || data.g.length || data.m?.length ||
    data.t?.length || data.b?.e?.length || data.b?.credits?.length || data.odo ||
    data.wallets?.length || data.vehicleObligations?.length || Object.keys(data.mo || {}).length ||
    Object.keys(data.b?.monthlyCat || {}).length);
}
function localStatus(cached=true, hasWork=true) {
  if (!cached) return statusText("No se pudo guardar en este dispositivo. Copia tus datos antes de cerrar.");
  if (portable) return statusText(hasWork ? "Guardado en este archivo local. Los movimientos no se sincronizan." :
    "Archivo local. Los movimientos se guardan en este dispositivo y no se sincronizan.");
  statusText(hasWork ? "Guardado en este dispositivo; no sincronizado." :
    "Sin sesión. Puedes guardar en este dispositivo o iniciar sesión para sincronizar.");
}
function lastSyncInfo() {
  try {
    const value=localStorage.getItem(K+"_last_synced");
    if(!value)return null;
    const date=new Date(value);
    if(!Number.isFinite(date.getTime()))return null;
    return {
      time:new Intl.DateTimeFormat("es-CO",{timeZone:"America/Bogota",hour:"numeric",minute:"2-digit"}).format(date),
      full:new Intl.DateTimeFormat("es-CO",{timeZone:"America/Bogota",dateStyle:"medium",timeStyle:"short"}).format(date),
    };
  } catch { return null; }
}
function refreshCloudRetry(){
  const panel=$("cloud-retry-notice");
  if(!panel)return;
  const retryable=Boolean(!portable&&cloudUser&&dirty&&!conflict&&!cacheWriteBlock()&&navigator.onLine&&lastStatusMessage.includes("nube pendiente"));
  panel.hidden=!retryable;
}
function refreshContinuityNotice() {
  const caveat=$("local-copy-notice");
  const retry=$("retry-local-copy");
  const showCaveat=Boolean(!portable && cloudUser && localSaveFailed);
  const retryHadFocus=document.activeElement===retry;
  caveat.hidden=!showCaveat;
  $("cst").dataset.localCopy=showCaveat?"failed":"";
  if (showCaveat) {
    $("local-copy-heading").textContent="No se guardó una copia en este dispositivo";
    $("local-copy-detail").textContent=cloudCopyConfirmed && !dirty
      ? "Tus datos están en la nube. Para recuperarlos, abre Mi moto con internet."
      : "La copia local no está al día. No cierres la app antes de guardar una copia o confirmar la sincronización.";
  } else if(retryHadFocus) {
    $("cst").tabIndex=-1;
    $("cst").focus({preventScroll:true});
  }
  $("offline-continuity").hidden=portable || navigator.onLine;
  const controller=navigator.serviceWorker?.controller;
  $("offline-continuity-text").textContent=controller
    ?"Puedes seguir usando la copia de esta app en el dispositivo. Los cambios se sincronizan al recuperar conexión."
    :"Puedes seguir mientras la app esté abierta. Para preparar el acceso sin internet, vuelve a abrir Mi Moto con conexión.";
  refreshCloudRetry();
}
const syncRecovery=document.createElement("aside");
syncRecovery.id="sync-recovery";
const cloudRetry=document.createElement("aside");
cloudRetry.id="cloud-retry-notice";
cloudRetry.className="continuity-notice";
cloudRetry.hidden=true;
cloudRetry.innerHTML='<p class="continuity-title">Sincronización pendiente</p><button type="button" class="sec" id="retry-cloud-save">Reintentar en la nube</button>';
$("t-ini").insertBefore(cloudRetry,$("offline-continuity"));
$("retry-cloud-save").onclick=async()=>{
  if(cloudRetry.hidden||busy||conflict||!navigator.onLine)return;
  const button=$("retry-cloud-save");
  button.disabled=true;
  try{await synchronize();}finally{
    button.disabled=false;
    refreshCloudRetry();
    if(cloudRetry.hidden&&document.activeElement===button){$("cst").tabIndex=-1;$("cst").focus({preventScroll:true});}
  }
};
syncRecovery.className="continuity-notice";
syncRecovery.hidden=true;
syncRecovery.innerHTML='<p class="continuity-title" id="sync-recovery-heading" role="status"></p><p id="sync-recovery-detail"></p>'+
  '<button type="button" class="sec" id="sync-copy-recovery">Descargar copia y borradores</button> '+
  '<button type="button" class="sec" id="sync-reload-recovery">Volver a cargar</button>';
document.querySelector("header.mast").after(syncRecovery);
$("sync-copy-recovery").onclick=()=>downloadRecovery();
$("sync-reload-recovery").onclick=()=>{
  if(window.confirm("¿Volver a cargar la copia guardada? Descarga una copia primero si necesitas conservar tus cambios sin guardar."))location.reload();
};
const statusText = (text, explicitState="") => {
  lastStatusMessage=text;
  const indicator = $("cst");
  const lower = text.toLowerCase();
  const state = explicitState || (text.includes("Sincronizado") ? "synced"
    : lower.includes("no se pudo") ? "error"
    : lower.includes("sin conexión") ? "offline"
    : lower.includes("archivo local") ? "portable"
    : lower.includes("no sincronizado") ? "local"
    : lower.includes("pendiente") ? "pending"
    : lower.includes("guardando") ? "saving"
    : lower.includes("sin sesión") || lower.includes("inicia sesión") ? "signed-out"
    : "info");
  const label = {
    synced: "Sincronizado",
    pending: "Guardado aquí · pendiente",
    offline: "Sin conexión",
    saving: "Guardando",
    local: "Guardado aquí",
    portable: "Archivo local",
    error: "No guardado",
    conflict: "Conflicto de pestañas",
    "signed-out": "Sin sesión",
    info: "Estado actualizado",
  }[state];
  const last=lastSyncInfo();
  indicator.textContent = (state === "local" || state === "portable" ? "💾 " : "☁️ ") + label + (last ? " · " + last.time : "");
  indicator.dataset.syncState = state;
  indicator.title = text + (last ? " · Última sincronización: " + last.full : "");
  refreshContinuityNotice();
  const localWarning=indicator.dataset.localCopy==="failed" ? " No se guardó una copia actualizada en este dispositivo." : "";
  syncRecovery.hidden=state!=="conflict" && (state!=="error"||Boolean(localWarning));
  if(!syncRecovery.hidden){
    $("sync-recovery-heading").textContent=state==="conflict"?"Cambio bloqueado":"Cambio no guardado";
    $("sync-recovery-detail").textContent=text;
  }
  indicator.title+=localWarning;
  indicator.setAttribute("aria-label", "Estado de sincronización: " + text + (last ? ". Última sincronización: " + last.full : "")+localWarning);
  const walletStatus=$("wallet-save-status");
  if(walletStatus && !walletStatus.hidden){
    const caption=state==="synced"?"Saldo sincronizado con tu cuenta."+localWarning:state==="pending"?"Saldo guardado en este dispositivo. Pendiente de sincronizar.":
      state==="saving"?"Guardando el saldo en la nube…":(state==="local"||state==="portable")?"Saldo guardado en este dispositivo.":text;
    walletStatus.textContent=caption;
    walletStatus.dataset.state=state;
  }
};
function persist() {
  try {
    localSaveFailed=!persistCache(JSON.stringify({revision,dirty,data:S}));
    return !localSaveFailed;
  } catch { localSaveFailed=true; return false; }
}
function migrateLegacyCreditQuotes(data) {
  const budget=data?.b;
  if(!budget || budget.legacyCreditQuotesMigrated || !budget.creditAmounts || !Array.isArray(budget.credits)) return false;
  const normalize=value=>String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").trim().toLocaleLowerCase("es-CO");
  const categoryNames=Object.keys(budget.cat||{});
  const creditCategories=new Map();
  for(const credit of budget.credits) {
    const match=categoryNames.find(name=>normalize(name)===normalize(credit?.name));
    if(match && credit?.id!=null) creditCategories.set(String(credit.id),match);
  }
  let migrated=false;
  for(const [month,amounts] of Object.entries(budget.creditAmounts)) {
    if(!/^\d{4}-\d{2}$/.test(month) || !amounts || typeof amounts!=="object") continue;
    const totals={};
    for(const [creditId,value] of Object.entries(amounts)) {
      const category=creditCategories.get(String(creditId));
      const amount=Number(value);
      if(category && Number.isFinite(amount) && amount>=0) totals[category]=(totals[category]||0)+amount;
    }
    for(const [category,amount] of Object.entries(totals)) {
      budget.monthlyCat ||= {};
      budget.monthlyCat[month] ||= {};
      if(!Object.prototype.hasOwnProperty.call(budget.monthlyCat[month],category)) {
        budget.monthlyCat[month][category]=amount;
        migrated=true;
      }
    }
  }
  if(migrated) budget.legacyCreditQuotesMigrated=true;
  return migrated;
}
// Only the selected date is compared. Remote changes to other dates, expenses,
// preferences, etc. can be applied without replacing an active journey form.
function compareJourneyDate(data,date) {
  const canonical = value => {
    if (Array.isArray(value)) return value.map(canonical);
    if (!value || typeof value !== "object") return value;
    return Object.fromEntries(Object.keys(value).sort().map(key=>[key,canonical(value[key])]));
  };
  const rows=(data.d||[]).filter(entry=>entry.f===date)
    .map(entry=>JSON.stringify(canonical(entry))).sort();
  return JSON.stringify([rows,canonical(data.k?.[date]??null),canonical(data.x?.[date]??null)]);
}
let journeyConflict=null;
const journeySyncPanel=document.createElement("section");
journeySyncPanel.id="journey-sync-conflict";
journeySyncPanel.className="card";
journeySyncPanel.hidden=true;
journeySyncPanel.setAttribute("aria-label","Conflicto de sincronización de jornada");
const journeySyncText=document.createElement("p");
journeySyncText.className="mute";
journeySyncText.setAttribute("role","status");
const journeyUseRemote=document.createElement("button");
journeyUseRemote.id="journey-use-remote";
journeyUseRemote.type="button";
journeyUseRemote.className="sec";
journeyUseRemote.textContent="Cargar versión sincronizada";
const journeyUseDraft=document.createElement("button");
journeyUseDraft.id="journey-keep-draft";
journeyUseDraft.type="button";
journeyUseDraft.textContent="Conservar mi borrador";
const journeySyncChoices=document.createElement("div");
journeySyncChoices.className="row";
journeySyncChoices.append(journeyUseRemote,journeyUseDraft);
journeySyncPanel.append(journeySyncText,journeySyncChoices);
$("journey-app-title").closest(".card").before(journeySyncPanel);

function clearJourneyConflict() {
  journeyConflict=null;
  journeySyncText.textContent="";
  journeySyncPanel.hidden=true;
}
window.MotoJourneyRefresh={
  onLoad:clearJourneyConflict,
  canRemoveApp(app){
    if(journeyConflict || $("i_"+app)?.value.trim() || journeyAppBonuses.has(app) || activeBonusApp===app && activeBonusKind){
      msg("Guarda o resuelve el borrador de Jornada antes de quitar esta app.");return false;
    }
    return true;
  },
  rebuildForApps(){
    const draft=captureJourneyForm(), pending=journeyConflict;
    syncApps();
    buildDay();
    $("f").value=draft.date;
    loadDay();
    if(draft.edited || pending) restoreJourneyForm({...draft,values:new Map([...draft.values,...(pending?.removed||[])])});
    if(pending){
      const after=compareJourneyDate(S,draft.date), removed=pending.removed.filter(([id])=>!APPS.includes(id.slice(2)));
      if(after!==pending.originalSignature || removed.length)
        showJourneyDraftConflict(draft.date,journeyFormBaseline,pending.originalSignature,after,removed);
    }
    refreshJourneySaveState();
    if(draft.edited || pending) restoreJourneyPlatformState(draft);
  },
  hasConflict:()=>Boolean(journeyConflict),
  canSave() {
    if (!journeyConflict) return true;
    journeySyncPanel.scrollIntoView({block:"nearest"});
    (journeyUseDraft.disabled?journeyUseRemote:journeyUseDraft).focus({preventScroll:true});
    return false;
  }
};
journeyUseRemote.onclick=()=>{
  if(!journeyConflict) return;
  buildDay();
  loadDay();
  window.MotoFormDrafts?.clear("journey");
  $("km").focus({preventScroll:true});
};
journeyUseDraft.onclick=()=>{
  if(!journeyConflict || journeyUseDraft.disabled) return;
  // Update only the draft baseline. The explicit "Actualizar jornada" action
  // must still be pressed, and the cloud revision guard still checks the write.
  journeyFormBaseline=journeyConflict.syncedBaseline;
  refreshJourneySaveState();
  clearJourneyConflict();
  window.MotoFormDrafts?.capture("journey");
  $("addD").focus({preventScroll:true});
};
function captureJourneyForm() {
  const inputs=[...$("journey-register").querySelectorAll("input")].filter(input=>input.id);
  const active=document.activeElement, platforms=$("more-journey-apps");
  return {
    date:journeyFormDate,
    appBonuses:new Map(journeyAppBonuses),
    bonusEditor:activeBonusKind?{app:activeBonusApp,kind:activeBonusKind,parts:bonusDraftParts()}:null,
    values:new Map(inputs.map(input=>[input.id,input.type==="checkbox"?input.checked:input.value])),
    baseline:journeyFormBaseline,
    edited:journeyFormSnapshot()!==journeyFormBaseline,
    signature:compareJourneyDate(S,journeyFormDate),
    manualHours:manualJourneyHours,
    expanded:!$("shift-options").hidden,
    platformsOpen:platforms ? !platforms.hidden : false,
    focusInPlatforms:Boolean(platforms?.contains(active)),
    focus:active && (inputs.includes(active) || active===$("toggle-journey-apps")) ? active.id : null
  };
}
function restoreJourneyForm(draft) {
  journeyAppBonuses=new Map(draft.appBonuses||[]);
  for (const [id,value] of draft.values) {
    const input=$(id);
    if (!(input instanceof HTMLInputElement) || !$("journey-register").contains(input)) continue;
    if (input.type==="checkbox") input.checked=value;
    else if (input.value!==value) input.value=value;
  }
  manualJourneyHours=draft.manualHours;
  expandShifts(draft.expanded);
  refreshShifts();
  formatJourneyBonusBadges();
  if(draft.bonusEditor && APPS.includes(draft.bonusEditor.app)){
    const {app,kind,parts}=draft.bonusEditor;
    selectInlineBonus(app,true);
    beginAppBonus(kind);
    $("bonus-amount").value=parts[0];
    $("bonus-included").checked=parts[1];
    refreshBonusPreview();
  }
  updateDayValue();
}
function restoreJourneyPlatformState(draft,{revealNewStored=false}={}) {
  const fields=$("more-journey-apps")?.querySelectorAll("input") || [];
  const newStored=revealNewStored && [...fields].some(field=>{
    const amount=positivePesos(field.value);
    return amount>0 && amount!==positivePesos(draft.values.get(field.id)??"");
  });
  toggleMoreJourneyApps(draft.platformsOpen || newStored);
  const focused=draft.focus && $(draft.focus);
  const target=focused?.getClientRects().length ? focused :
    draft.focusInPlatforms ? $("toggle-journey-apps") : null;
  if(target?.getClientRects().length && document.activeElement!==target) target.focus({preventScroll:true});
}
function showJourneyDraftConflict(date,syncedBaseline,originalSignature,after,removed) {
  journeyConflict={syncedBaseline,originalSignature,removed};
  const hasRemote=Boolean(S.k[date]||S.x[date]||S.d.some(entry=>entry.f===date));
  const lead=originalSignature!==after
    ? (hasRemote?"La jornada cambió en otro dispositivo. ":"La jornada se borró en otro dispositivo. ")
    : "";
  journeySyncText.textContent=lead+"Tu borrador sigue aquí. "+(removed.length?
    "Ya no están disponibles estas apps: "+removed.map(([id,value])=>id.slice(2)+": "+value).join(", ")+". Anota esos importes antes de cargar la versión sincronizada.":
    "Puedes cargar la jornada sincronizada o conservar el borrador y guardarlo cuando lo revises.");
  journeyUseDraft.disabled=Boolean(removed.length);
  journeySyncPanel.hidden=false;
}

// Browser-only working copies. Never put these in S, the cloud queue, or an export.
// Independent per-form keys prevent a change in one form from replacing the other.
const formDraftMirror=new Map();
const formDraftNotice={};
let recoveringFormDrafts=false;
for(const [kind,anchor] of [["journey","journey-app-title"],["expense","expense-register"]]){
  const target=$(anchor), status=document.createElement("p");
  status.id="local-"+kind+"-draft";
  status.className="mute";
  status.setAttribute("role","status");
  status.hidden=true;
  if(kind==="journey")target.after(status);
  else target.querySelector(".expense-register-heading").after(status);
  formDraftNotice[kind]=status;
}
function formDraftStatus(kind,message=""){
  const node=formDraftNotice[kind];
  if(node.textContent!==message)node.textContent=message;
  node.hidden=!message;
}
const draftSlot=kind=>cacheKey+"_form-draft-v1_"+kind;
function writeFormDraft(kind,value){
  const key=draftSlot(kind), failed="No se pudo actualizar el borrador en este dispositivo. No cierres la app sin guardar.";
  try {
    const found=localStorage.getItem(key);
    if(formDraftMirror.has(key) && formDraftMirror.get(key)!==found){
      formDraftStatus(kind,"Otra pestaña cambió este borrador. Lo que escribas aquí no se recuperará al recargar.");
      return false;
    }
    const next=value?JSON.stringify(value):null;
    if(next!==found){
      if(next===null)localStorage.removeItem(key);
      else localStorage.setItem(key,next);
    }
    formDraftMirror.set(key,next);
    formDraftStatus(kind,value?"Borrador guardado solo en este dispositivo. Aún no es un movimiento.":"");
    return true;
  }catch{
    formDraftStatus(kind,failed);
    return false;
  }
}
function captureLocalJourneyDraft(){
  const draft=captureJourneyForm();
  if((!draft.edited&&!journeyConflict)||!validISODate(draft.date))return null;
  return {
    date:draft.date,signature:journeyConflict?.originalSignature??draft.signature,
    values:[...new Map([...(journeyConflict?.removed||[]),...draft.values])],
    appBonuses:[...draft.appBonuses],bonusEditor:draft.bonusEditor,
    manualHours:draft.manualHours,expanded:draft.expanded,platformsOpen:draft.platformsOpen
  };
}
function restoreLocalJourneyDraft(draft){
  if(!draft || !validISODate(draft.date) || typeof draft.signature!=="string" ||
    !Array.isArray(draft.values)||!Array.isArray(draft.appBonuses))return false;
  if(draft.values.some(pair=>!Array.isArray(pair)||typeof pair[0]!=="string"||
    !["string","boolean"].includes(typeof pair[1])))return false;
  const values=new Map(draft.values);
  // The date is restored through loadDay; it cannot be overridden by a stored input.
  values.set("f",draft.date);
  const bonuses=draft.appBonuses.filter(pair=>Array.isArray(pair)&&APPS.includes(pair[0])&&Array.isArray(pair[1]))
    .map(([app,items])=>[app,items.filter(item=>item&&bonusKinds.includes(item.kind)&&
      Number.isSafeInteger(item.amount)&&item.amount>0&&typeof item.included==="boolean")]);
  const be=draft.bonusEditor;
  const bonusEditor=be&&APPS.includes(be.app)&&bonusKinds.includes(be.kind)&&
    Array.isArray(be.parts)&&typeof be.parts[0]==="string"&&typeof be.parts[1]==="boolean"?be:null;
  const removed=[...values].filter(([id,value])=>id.startsWith("i_")&&!APPS.includes(id.slice(2))&&value&&positivePesos(value)!==0);
  $("f").value=draft.date;
  journeyFollowsToday=false;
  loadDay();
  const baseline=journeyFormBaseline, current=compareJourneyDate(S,draft.date);
  restoreJourneyForm({...draft,values,appBonuses:bonuses,bonusEditor,
    manualHours:typeof draft.manualHours==="string"?draft.manualHours:""});
  toggleMoreJourneyApps(Boolean(draft.platformsOpen)||[...values].some(([id,v])=>
    id.startsWith("i_") && !PRIMARY_JOURNEY_APPS.includes(id.slice(2)) && Boolean(v)));
  // A successful record transaction followed by a failed removal must not
  // turn an identical form back into a conflict or a queued write.
  if(journeyFormSnapshot()===baseline&&!removed.length)return false;
  if(current!==draft.signature||removed.length)
    showJourneyDraftConflict(draft.date,baseline,draft.signature,current,removed);
  return true;
}
function recoverFormDrafts(){
  recoveringFormDrafts=true;
  try{
    for(const kind of ["journey","expense"]){
      const key=draftSlot(kind);
      formDraftStatus(kind);
      try{
        const raw=localStorage.getItem(key);
        // Keep a newer draft already typed in this view while sign-in resolved.
        if(kind==="journey"?captureLocalJourneyDraft():window.MotoExpenseRefresh.captureLocal())continue;
        formDraftMirror.set(key,raw);
        if(!raw)continue;
        const value=JSON.parse(raw);
        const restored=kind==="journey"?restoreLocalJourneyDraft(value):window.MotoExpenseRefresh.restoreLocal(value);
        if(restored)formDraftStatus(kind,"Borrador recuperado de este dispositivo. Revisa antes de guardar.");
        else writeFormDraft(kind,null);
      }catch{
        formDraftStatus(kind,"No se pudo recuperar el borrador de este dispositivo. No se cambió ningún movimiento.");
      }
    }
  }finally{recoveringFormDrafts=false;}
}
function persistLocalFormDraft(kind,{clearIfClean=false}={}){
  if(recoveringFormDrafts)return;
  const v=kind==="journey"?captureLocalJourneyDraft():window.MotoExpenseRefresh.captureLocal();
  if(v || (clearIfClean && formDraftMirror.get(draftSlot(kind))))writeFormDraft(kind,v);
}
window.MotoFormDrafts={
  capture:persistLocalFormDraft,
  clear(kind){if(!recoveringFormDrafts&&formDraftMirror.get(draftSlot(kind)))writeFormDraft(kind,null);}
};
for(const event of ["input","change"]) document.addEventListener(event,e=>{
  if(e.target.closest?.("#journey-register") && e.target.id!=="f")
    persistLocalFormDraft("journey",{clearIfClean:true});
  if(e.target.closest?.("#expense-register"))
    persistLocalFormDraft("expense",{clearIfClean:true});
});
document.addEventListener("click",e=>{
  if(e.target.closest?.("#bonus-done,#bonus-cancel,[data-shift-now],#shift-toggle,#toggle-journey-apps"))
    persistLocalFormDraft("journey",{clearIfClean:true});
});
document.addEventListener("keydown",e=>{
  if(e.target.closest?.("#bonus-inline") && ["Enter","Escape"].includes(e.key))
    persistLocalFormDraft("journey",{clearIfClean:true});
});
const captureFormDraftsBeforePause=()=>{
  persistLocalFormDraft("journey");
  persistLocalFormDraft("expense");
};
window.addEventListener("pagehide",captureFormDraftsBeforePause);
document.addEventListener("visibilitychange",()=>{
  if(document.hidden)captureFormDraftsBeforePause();
});
function displayData(data,{preserveJourney=false,preserveExpense=preserveJourney}={}) {
  if (!preserveJourney){
    window.MotoCostDraft?.clear();
    window.MotoMaintenanceIntervalDrafts?.clear();
    window.MotoPartQuoteDrafts?.clear();
  }
  if (data.clearedAt) clearLegacyCopies();
  const draft=preserveJourney?captureJourneyForm():null;
  const expenseDraft=preserveExpense?window.MotoExpenseRefresh?.capture():null;
  const pending=draft?journeyConflict:null;
  const migrated=migrateLegacyCreditQuotes(data);
  const appFieldsBefore=APPS.join("\u0000");
  S = data; fix(); resetUndoBaseline(); syncApps(); buildBud();
  let removed=[];
  if (!draft) {
    buildDay();
    loadDay();
  } else {
    const after=compareJourneyDate(S,draft.date);
    const remoteChanged=draft.signature!==after;
    const appsChanged=appFieldsBefore!==APPS.join("\u0000");
    const activeDraft=draft.edited||pending;
    const appliedBaseline=pending?.originalSignature??draft.signature;
    removed=[...draft.values].filter(([id,value])=>id.startsWith("i_") && !APPS.includes(id.slice(2)) && value && positivePesos(value)!==0);
    const removedValues=pending?.removed?new Map(pending.removed):new Map();
    for(const pair of removed) removedValues.set(...pair);
    removed=[...removedValues].filter(([id])=>!APPS.includes(id.slice(2)));
    if (appsChanged || (remoteChanged && !activeDraft)) {
      buildDay();
      $("f").value=draft.date;
      loadDay();
    }
    let syncedBaseline=appsChanged?journeyFormBaseline:(pending?.syncedBaseline??draft.baseline);
    if (activeDraft && remoteChanged && !appsChanged) {
      // Read the new baseline without replacing the DOM node focused by Safari.
      // Only the draft values are restored; confirmed state stays in S.
      $("f").value=draft.date;
      loadDay();
      syncedBaseline=journeyFormBaseline;
    }
    if (activeDraft || !remoteChanged) {
      if (appsChanged || remoteChanged) restoreJourneyForm({...draft,values:new Map([...removedValues,...draft.values])});
      else updateDayValue();
      // Keep date-change warnings and editing semantics on the synced baseline.
      journeyFormBaseline=syncedBaseline;
      refreshJourneySaveState();
    }
    if (activeDraft && (appliedBaseline!==after || removed.length)) {
      showJourneyDraftConflict(draft.date,syncedBaseline,appliedBaseline,after,removed);
    } else clearJourneyConflict();
    if(appsChanged || remoteChanged) restoreJourneyPlatformState(draft,{revealNewStored:!activeDraft && remoteChanged});
  }
  all();
  window.MotoExpenseRefresh?.restore(expenseDraft);
  loadPartQuote();
  if(migrated) dirty=true;
}
if (portable) {
  const cached = storedJSON(cacheKey);
  if (validStoredData(cached?.data)) {
    revision = Number(cached.revision) || 0;
    dirty = Boolean(cached.dirty);
    displayData(cached.data);
  } else dirty = Boolean(_raw);
  $("export-full").disabled = false;
} else {
  const local = guestSnapshot();
  if (local) displayData(local);
  dirty = false;
  $("export-full").disabled = false;
}
function renderMastDate(day=motoDay()){
  const heading=$("today");
  heading.dateTime=day;
  heading.textContent="SEM "+String(currentWeek(motoCivilDate(day)).number).padStart(2,"0")+"  "+fd(day);
}
renderMastDate();
const resolveButton = document.createElement("button");
resolveButton.className = "sec"; resolveButton.hidden = true;
resolveButton.textContent = "Revisar versiones";
$("cst").after(resolveButton);
const guestImportBox = document.createElement("div");
guestImportBox.id = "guest-import";
guestImportBox.hidden = true;
const guestImportText = document.createElement("p");
guestImportText.className = "mute";
const guestImportButton = document.createElement("button");
guestImportButton.type = "button";
guestImportButton.className = "sec";
guestImportButton.textContent = "Importar datos de este dispositivo";
const guestExportButton = document.createElement("button");
guestExportButton.type = "button";
guestExportButton.className = "sec";
guestExportButton.textContent = "Descargar respaldo local";
guestImportBox.append(guestImportText,guestImportButton,guestExportButton);
$("export-empty").parentElement.after(guestImportBox);
function refreshGuestImport(remoteEmpty) {
  const available = !portable && !!cloudUser && guestHasWork(guestSnapshot());
  guestImportBox.hidden = !available;
  guestImportButton.hidden = !available || remoteEmpty !== true;
  guestExportButton.hidden = !available;
  guestImportText.textContent = !available ? "" : remoteEmpty === true ?
    "Hay datos guardados sin sesión. Puedes importarlos a esta cuenta vacía o conservarlos separados." :
    "Hay datos guardados sin sesión. Se conservan por separado y no reemplazarán los de tu cuenta.";
}
guestExportButton.onclick = () => {
  const snapshot = guestSnapshot();
  if (snapshot) downloadPortable(true,snapshot);
};
guestImportButton.onclick = async () => {
  if (!cloudUser || busy || conflict || dirty) return;
  const guest = guestSnapshot();
  if (!guestHasWork(guest)) return refreshGuestImport(false);
  const blocked=cacheWriteBlock();
  if(blocked){guestImportText.textContent=blocked;statusText(blocked,"conflict");return;}
  if (!confirm("¿Copiar los datos guardados sin sesión a esta cuenta vacía? La copia del dispositivo se conservará.")) return;
  busy=true;
  document.body.inert=true;
  guestImportButton.disabled=true;
  try {
    const remote = await readAccount();
    if(cacheWriteBlock()){guestImportText.textContent="La importación se detuvo porque cambió la copia local.";return;}
    if (remote.data != null || dirty) {
      refreshGuestImport(false);
      guestImportText.textContent = "La cuenta ya tiene datos o cambios pendientes. No se importó ni reemplazó nada.";
      return;
    }
    const result = await MotoCloud.writeAccount(cloudUser.id,remote.version,guest);
    if (!result) {
      refreshGuestImport(false);
      guestImportText.textContent = "La cuenta cambió mientras se importaba. No se reemplazó ningún dato.";
      return;
    }
    revision=result.version;
    displayData(guest);
    dirty=false;
    cloudCopyConfirmed=true;
    persist();
    storageSet(K+"_last_synced",new Date().toISOString());
    statusText("✓ Sincronizado con tu cuenta");
    refreshGuestImport(false);
    guestImportText.textContent="Importación completa. La copia del dispositivo se conservó.";
  } catch {
    guestImportText.textContent="No se pudo importar ahora. Tu copia local sigue intacta.";
  } finally {
    guestImportButton.disabled=false;
    document.body.inert=false;
    busy=false;
  }
};
function markConflict() {
  conflict = true; resolveButton.hidden = false;
  statusText(persist() ? "Hay cambios en dos dispositivos. Tu copia local está pendiente." :
    "No se pudo guardar esta versión en el dispositivo. Copia tus datos antes de cerrar.");
}
resolveButton.onclick = async () => {
  if (!cloudUser || busy || !conflict) return;
  const blocked=cacheWriteBlock();
  if(blocked){statusText(blocked,"conflict");return;}
  busy=true;
  resolveButton.disabled=true;
  try {
    const remote = await readAccount();
    if(cacheWriteBlock())return statusText("La revisión de versiones se detuvo porque cambió la copia local.","conflict");
    const choice = prompt("Escribe NUBE para conservar la versión de tu cuenta o LOCAL para enviar la de este dispositivo. Primero puedes descargar un respaldo con tus cambios en Ajustes.");
    const selected = choice?.trim().toUpperCase();
    if (selected !== "NUBE" && selected !== "LOCAL") return;
    if (selected === "NUBE") {
      if (!confirm("¿Cargar la versión de la nube y descartar los cambios locales no sincronizados?")) return;
      displayData(remote.data || blankAccountData(),{preserveJourney:true});
      dirty=false;
    } else if (!confirm("¿Reemplazar la versión de la nube con los cambios de este dispositivo?")) return;
    revision=remote.version;
    conflict=false;
    resolveButton.hidden=true;
    persist();
  } catch { statusText("Sin conexión. Vuelve a intentar."); }
  finally { busy=false; resolveButton.disabled=false; }
  if (!conflict) synchronize();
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
function clearIdentityDrafts() {
  window.MotoWalletDrafts?.clear();
  // A draft (including its selected date) belongs only to the account that opened it.
  journeyFollowsToday=true;
  $("f").value=motoDay();
  loadDay();
  clearExpenseForm("moto");
  selectWallet();
  for (const id of ["cloud-password","profile-new-password","profile-confirm-password"]) {
    const field=$(id);
    if (field) field.value="";
  }
  document.querySelectorAll("dialog[open]").forEach(dialog=>{
    // Keep the account page visible through login/logout. Other dialogs can
    // contain forms belonging to the previous account and must close.
    if(dialog.id==="settings-dialog" && dialog.contains($("cloud-login")) && !$("cloud-login").hidden) return;
    dialog.close();
  });
}
function activateCloudUser(user) {
  if (cloudUser?.id === user.id) return;
  captureFormDraftsBeforePause();
  cloudUser = user;
  refreshGuestImport(false);
  K = rootDataKey + "_user_" + user.id;
  selectCache(K + "_cloud");
  revision = 0; dirty = false; conflict = false; resolveButton.hidden = true;
  localSaveFailed=false;
  cloudCopyConfirmed=false;
  const cached = storedJSON(cacheKey);
  if (validStoredData(cached?.data)) {
    revision = Number(cached.revision) || 0;
    dirty = Boolean(cached.dirty);
    displayData(cached.data);
  } else displayData(blankAccountData());
  clearIdentityDrafts();
  recoverFormDrafts();
}
function setupProfileManagement(user, localOnly) {
  let profileUser = user || null;
  const nameInput = $("profile-name");
  const state = $("profile-account-state");
  const saveName = $("profile-name-save");
  const newPassword = $("profile-new-password");
  const confirmPassword = $("profile-confirm-password");
  const savePassword = $("profile-password-save");
  if (!nameInput || !state) return;
  const savedName = storageGet("moto_profile_name") || "";
  nameInput.value = profileUser?.user_metadata?.full_name || profileUser?.user_metadata?.name || savedName;
  const render = () => {
    const loggedIn = Boolean(profileUser?.id);
    const email = profileUser?.email;
    state.textContent = localOnly
      ? (email ? "Cuenta " + email + " conectada solo para administrar el perfil. Los movimientos permanecen en este dispositivo." : "Inicia sesión o crea una cuenta para administrar tu perfil.")
      : (email ? "Sesión activa: " + email : "Inicia sesión o crea una cuenta para continuar.");
    $("cloud-sign-out").hidden = !loggedIn;
    $("profile-management").hidden = !loggedIn;
    $("cloud-login-heading").hidden = loggedIn;
    $("cloud-login-status").hidden = loggedIn;
    $("cloud-login").setAttribute("aria-label", loggedIn ? "Mi perfil" : "Acceso a tu cuenta");
    $("profile-management").open = false;
    for (const id of ["cloud-email", "cloud-password", "cloud-login-button", "cloud-sign-up"]) {
      const field = $(id);
      field.hidden = loggedIn || (localOnly && id === "cloud-sign-up");
      const label = id === "cloud-email" ? document.querySelector('label[for="cloud-email"]')
        : id === "cloud-password" ? document.querySelector('label[for="cloud-password"]') : null;
      if (label) label.hidden = loggedIn;
    }
    const display = profileUser?.user_metadata?.full_name || profileUser?.user_metadata?.name || storageGet("moto_profile_name") || profileUser?.email || "";
    const trigger = $("cloud-account-toggle");
    trigger.dataset.session = loggedIn ? "active" : "signed-out";
    trigger.textContent = loggedIn && display ? display.slice(0,1).toUpperCase() : "👤";
    trigger.title = loggedIn ? "Abrir perfil" : "Iniciar sesión";
    trigger.setAttribute("aria-label", loggedIn ? "Abrir perfil" : "Iniciar sesión");
    $("cloud-login-button").textContent = localOnly ? "Iniciar sesión para administrar" : "Iniciar sesión";
    $("cloud-login-button").disabled = false;
  };
  saveName.onclick = async () => {
    const name = nameInput.value.trim();
    if (!name) { state.textContent = "Escribe un nombre para el perfil."; return; }
    if (profileUser) {
      try { profileUser = await MotoCloud.updateUser({data:{full_name:name}}); }
      catch (error) { state.textContent = error.message || "No se pudo guardar el nombre."; return; }
    }
    storageSet("moto_profile_name", name);
    state.textContent = profileUser ? "Nombre del perfil guardado." : "Nombre guardado en este dispositivo.";
    $("cloud-account-toggle").textContent = name.slice(0,1).toUpperCase();
  };
  savePassword.onclick = async () => {
    const first = newPassword.value;
    if (!profileUser) { state.textContent = "Inicia sesión para cambiar la contraseña."; return; }
    if (first.length < 8) { state.textContent = "La contraseña debe tener al menos 8 caracteres."; return; }
    if (first !== confirmPassword.value) { state.textContent = "Las contraseñas no coinciden."; return; }
    savePassword.disabled = true;
    try {
      profileUser = await MotoCloud.updateUser({password:first});
      newPassword.value = ""; confirmPassword.value = "";
      state.textContent = "Contraseña actualizada.";
    } catch (error) { state.textContent = error.message || "No se pudo cambiar la contraseña."; }
    finally { savePassword.disabled = false; }
  };
  render();
  return { setUser(next) { profileUser = next || null; $("profile-name").value = profileUser?.user_metadata?.full_name || profileUser?.user_metadata?.name || storageGet("moto_profile_name") || ""; render(); }, getUser() { return profileUser; } };
}
function setupCloudLogin() {
  const panel = $("cloud-login"), email = $("cloud-email"), password = $("cloud-password");
  const status = $("cloud-login-status"), loginButton = $("cloud-login-button");
  const signUpButton = $("cloud-sign-up"), signOutButton = $("cloud-sign-out");
  const accountToggle = $("cloud-account-toggle");
  const profileNotice = message => {
    status.textContent = message;
    status.hidden = false;
  };
  panel.hidden = true;
  email.value = storageGet("moto_cloud_email") || "";
  accountToggle.onclick = () => {
    panel.hidden = !panel.hidden;
    accountToggle.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) panel.scrollIntoView({block:"nearest", behavior:"smooth"});
  };
  if (portable) {
    $("cloud-login-heading").textContent = "Perfil de esta copia";
    status.textContent = "Los movimientos se guardan solo en este dispositivo y no se sincronizan.";
    const profile = setupProfileManagement(null, true);
    loginButton.textContent = "Iniciar sesión para administrar";
    loginButton.onclick = async () => {
      const address = email.value.trim().toLowerCase();
      if (!address || !password.value) { status.textContent = "Escribe el correo y la contraseña de tu cuenta."; return; }
      loginButton.disabled = true;
      try {
        const user = await MotoCloud.signIn(address, password.value);
        storageSet("moto_cloud_email", address);
        password.value = ""; profile.setUser(user);
        status.textContent = "Sesión activa para administrar la cuenta. Los registros de la copia siguen locales.";
      } catch (error) { status.textContent = error.message || "No se pudo iniciar sesión."; }
      finally { loginButton.disabled = false; }
    };
    signOutButton.onclick = () => { MotoCloud.signOut(); password.value = ""; profile.setUser(null); status.textContent = "Sesión cerrada. Los datos de esta copia siguen guardados en este dispositivo."; };
    MotoCloud.currentUser().then(user => { if (user) profile.setUser(user); }).catch(() => {});
    return;
  }
  localStatus(true,guestHasWork(guestSnapshot()));
  status.textContent = "Sin sesión, tus movimientos se guardan solo en este dispositivo. Inicia sesión para sincronizar los de tu cuenta.";
  if (previewIsolated) {
    $("cloud-login-heading").textContent = "Sincronizar con mi cuenta";
    status.textContent = "Usa el mismo correo de la app original. Los movimientos y presupuestos se compartirán entre ambas apps.";
  }
  const profile = setupProfileManagement(null, false);
  loginButton.onclick = async () => {
    const address = email.value.trim().toLowerCase();
    if (!address || !password.value) { status.textContent = "Escribe tu correo y contraseña."; return; }
    if (localSaveFailed && !persist()) {
      status.textContent="No se pudo guardar la copia local. Descarga un respaldo antes de iniciar sesión.";
      return;
    }
    ++authGeneration;
    loginButton.disabled = true; signUpButton.disabled = true;
    try {
      const user = await MotoCloud.signIn(address, password.value);
      if (localSaveFailed && !persist()) {
        MotoCloud.signOut();
        status.textContent="La copia local no se pudo guardar. Descarga un respaldo de tus cambios antes de iniciar sesión.";
        return;
      }
      storageSet("moto_cloud_email", address); activateCloudUser(user); profile.setUser(user);
      password.value = "";
      if (previewIsolated) status.textContent = "Conectando con los datos de la app original…";
      synchronize();
    } catch (error) { status.textContent = error.message || "No se pudo iniciar sesión."; }
    finally { loginButton.disabled = false; signUpButton.disabled = false; }
  };
  signUpButton.onclick = async () => {
    const address = email.value.trim().toLowerCase();
    if (!address || password.value.length < 8) { status.textContent = "Escribe tu correo y una contraseña de al menos 8 caracteres."; return; }
    if (localSaveFailed && !persist()) {
      status.textContent="No se pudo guardar la copia local. Descarga un respaldo antes de crear una cuenta.";
      return;
    }
    ++authGeneration;
    loginButton.disabled = true; signUpButton.disabled = true;
    try {
      const result = await MotoCloud.signUp(address, password.value);
      storageSet("moto_cloud_email", address); password.value = "";
      if (result.needsConfirmation) status.textContent = "Cuenta creada. Revisa tu correo para confirmar la dirección y luego inicia sesión.";
      else if(localSaveFailed && !persist()) {
        MotoCloud.signOut();
        status.textContent="Cuenta creada. Descarga un respaldo de tus cambios locales antes de iniciar sesión.";
      } else { activateCloudUser(result.user); profile.setUser(result.user); synchronize(); }
    } catch (error) { status.textContent = error.message || "No se pudo crear la cuenta."; }
    finally { loginButton.disabled = false; signUpButton.disabled = false; }
  };
  signOutButton.onclick = () => {
    if (busy) { profileNotice("Espera a que termine la sincronización antes de cerrar sesión."); return; }
    if (dirty && !persist()) {
      profileNotice("No se pudo guardar una copia local de tus cambios. Descarga un respaldo antes de cerrar sesión.");
      return;
    }
    ++authGeneration;
    try { MotoCloud.signOut(); } catch {
      profileNotice("No se pudo cerrar la sesión en este dispositivo. Revisa el almacenamiento e inténtalo de nuevo.");
      return;
    }
    captureFormDraftsBeforePause();
    cloudUser = null; K = rootDataKey; selectCache(K + "_cloud");
    revision=0; dirty=false; conflict=false; localSaveFailed=false; cloudCopyConfirmed=false; resolveButton.hidden=true;
    const local = guestSnapshot();
    displayData(local || blankAccountData());
    clearIdentityDrafts();
    recoverFormDrafts();
    profile.setUser(null); refreshGuestImport(false);
    localStatus(true,guestHasWork(local));
    status.textContent = "Sesión cerrada. Los cambios pendientes quedan en este dispositivo hasta que vuelvas a entrar a esa cuenta.";
  };
  const openingGeneration = authGeneration;
  MotoCloud.currentUser().then(user => {
    if (openingGeneration === authGeneration && user && (!localSaveFailed || persist())) {
      activateCloudUser(user); profile.setUser(user); synchronize();
    } else if(openingGeneration===authGeneration && !cloudUser) recoverFormDrafts();
  }).catch(() => {
    if(openingGeneration===authGeneration && !cloudUser) recoverFormDrafts();
    if (openingGeneration === authGeneration) status.textContent = "No se pudo comprobar la sesión. Tus datos locales siguen en este dispositivo.";
  });
}
function queueSave({requireLocal=false}={}) {
  const blocked=cacheWriteBlock();
  if(blocked){
    if(!requireLocal)localSaveFailed=true;
    statusText(blocked,"conflict");
    return false;
  }
  const previousDirty=dirty, previousLocalSaveFailed=localSaveFailed;
  dirty = !portable && !!cloudUser;
  const cached = persist();
  // A transaction that did not reach durable storage must not enter the cloud queue.
  if(!cached && requireLocal) {
    dirty=previousDirty;
    localSaveFailed=previousLocalSaveFailed;
    statusText("No se pudo guardar este cambio en el dispositivo. Reintenta antes de cerrar.");
    return false;
  }
  if (dirty) cloudCopyConfirmed=false;
  if (portable || !cloudUser) {
    localStatus(cached);
    return cached;
  }
  statusText(!navigator.onLine
    ? cached ? "Sin conexión · cambios guardados en este dispositivo"
      : "No se pudo guardar en este dispositivo y no hay conexión. Copia tus datos antes de cerrar."
    : cached ? "Cambios pendientes de sincronizar…"
      : "Guardando en la nube; no hay respaldo local todavía.");
  if (conflict) markConflict(); else synchronize();
  return cached;
}
async function synchronize() {
  if (portable || !cloudUser) return;
  if (busy || conflict) return;
  const blocked=cacheWriteBlock();
  if(blocked){
    // Startup may queue briefly for the lease; its grant resumes the sync.
    if(blocked===otherTabHint||dirty)statusText(blocked,"conflict");
    return;
  }
  busy=true;
  const owner=cloudUser.id, generation=authGeneration;
  const sameOwner=()=>cloudUser?.id===owner && authGeneration===generation;
  try {
    let remoteEmpty=false;
    if (!dirty) {
      const remote = await readAccount();
      if (!sameOwner()) return;
      if(cacheChanged())return statusText(otherTabHint,"conflict");
      if (dirty && revision !== remote.version) return markConflict();
      if (!dirty && remote.version !== revision) displayData(remote.data || blankAccountData(),{preserveJourney:true});
      revision = remote.version;
      remoteEmpty=remote.data == null && !dirty;
      persist();
    }
    while (dirty) {
      const blocked=cacheWriteBlock();
      if(blocked)return statusText(blocked,"conflict");
      const snapshot = JSON.stringify(S);
      let result;
      try {
        result = await writeAccount(JSON.parse(snapshot));
        if (!sameOwner()) return;
      } catch (error) {
        if (!sameOwner()) return;
        // An insert race can be signaled as an HTTP error rather than an empty CAS result.
        const latest = navigator.onLine ? await readAccount().catch(()=>null) : null;
        if (!sameOwner()) return;
        if (latest && latest.version !== revision) return markConflict();
        throw error;
      }
      if (!result) return markConflict();
      revision = result.version;
      remoteEmpty=false;
      dirty = JSON.stringify(S) !== snapshot;
      persist();
    }
    cloudCopyConfirmed=true;
    refreshGuestImport(remoteEmpty);
    $("export-full").disabled = false;
    storageSet(K+"_last_synced",new Date().toISOString());
    if(cacheChanged())statusText(otherTabHint,"conflict");
    else statusText("✓ Sincronizado con tu cuenta");
  } catch {
    if (!sameOwner()) return;
    statusText(dirty && !persist()
      ? "No se pudo guardar en el dispositivo. Copia tus datos antes de cerrar."
      : !navigator.onLine ? (dirty ? "Sin conexión · cambios guardados en este dispositivo" : "Sin conexión con la nube")
      : dirty ? "Guardado en este dispositivo · nube pendiente" : "Sin conexión con la nube");
  } finally {
    busy=false;
    refreshCloudRetry();
    // A switched account should never receive a response from its predecessor.
    if (!sameOwner() && cloudUser) void synchronize();
  }
}
$("retry-local-copy").onclick=()=>{
  if (!cloudUser || portable || !localSaveFailed) return;
  if(busy) { msg("Espera a que termine la sincronización e inténtalo de nuevo."); return; }
  const saved=persist();
  statusText(lastStatusMessage || (cloudCopyConfirmed ? "✓ Sincronizado con tu cuenta" : "Estado actualizado"));
  msg(saved?"Ya hay una copia actualizada en este dispositivo.":"No se pudo guardar la copia. Revisa el espacio disponible e inténtalo otra vez.");
};
$("offline-open-backup").onclick=()=>{
  if(window.MotoSettingsRedesign) window.MotoSettingsRedesign.open("respaldo",$("offline-open-backup"));
  else showTab("set");
};
// Update calendar-dependent views; only a clean form following Hoy advances.
let calendarDay=motoDay(), rolloverTimer;
function refreshCalendarOnReturn() {
  const now=new Date(), day=motoDay(now);
  if(day!==calendarDay) {
    if(IP==="semana" && (weekOffset<0 || selectedWeekDay)) {
      // An explicitly selected historical week/day must stay on its calendar dates.
      const before=currentWeek(new Date(calendarDay+"T12:00:00")).start;
      const after=currentWeek(motoCivilDate(day)).start;
      weekOffset=Math.min(0,weekOffset-Math.round((Date.parse(after)-Date.parse(before))/604800000));
    }
    calendarDay=day;
    renderMastDate(day);
    renderIni();
    if($("t-res").classList.contains("on")) renderRes();
    renderIni2();
  }
  refreshJourneyDateForToday(day);
  window.MotoExpenseRefresh?.refreshDateForToday?.(day);
  clearTimeout(rolloverTimer);
  if(!document.hidden) {
    const midnight=Date.parse(day+"T00:00:00-05:00")+86400000;
    rolloverTimer=setTimeout(refreshCalendarOnReturn,Math.max(250,midnight-now+200));
  }
}
function resumeApp(){
  acquireLocalWriteLease();
  refreshCalendarOnReturn();
  refreshContinuityNotice();
  if(navigator.onLine) void synchronize();
}
window.addEventListener("online",resumeApp);
window.addEventListener("offline",()=>{
  refreshContinuityNotice();
  if (!cloudUser) return;
  statusText(dirty && localSaveFailed
    ? "No se pudo guardar en el dispositivo y no hay conexión. Copia tus datos antes de cerrar."
    : dirty ? "Sin conexión · cambios pendientes guardados en este dispositivo" : "Sin conexión con la nube");
});
window.addEventListener("focus",resumeApp);
// Safari installed to the Home Screen can resume via visibilitychange or
// pageshow (including back/forward cache) without dispatching a focus event.
document.addEventListener("visibilitychange",()=>{
  if(!document.hidden) resumeApp();
  else {clearTimeout(rolloverTimer);releaseLocalWriteLease();}
});
window.addEventListener("pagehide",releaseLocalWriteLease);
window.addEventListener("pageshow",resumeApp);
refreshCalendarOnReturn();
refreshContinuityNotice();
acquireLocalWriteLease();
setInterval(()=>{if(dirty && !document.hidden) synchronize()},15000);
setupCloudLogin();
if (portable) {recoverFormDrafts();localStatus(true,guestHasWork(S));}
else if(window.isSecureContext && navigator.serviceWorker && typeof navigator.serviceWorker.register==="function"){
  const version=document.querySelector('meta[name="release"]')?.content;
  if(version && navigator.onLine) {
    const prepareOffline=()=>navigator.serviceWorker.register("/moto-offline.js?v="+encodeURIComponent(version),{updateViaCache:"none"}).catch(()=>{});
    if(document.readyState==="complete")void prepareOffline();
    else window.addEventListener("load",prepareOffline,{once:true});
  }
}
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
    ".sec-tab.on .tile .num, .sec-tab.on .big, .sec-tab.on .kv b, .sec-tab.on .expense-amount, .sec-tab.on .vehicle-field strong, .sec-tab.on .close-totals output, #t-ini.on #wallet-summary b, #t-ini.on .home-operation-value"
  )].filter(el => el.clientWidth);
  const sizes = elements.map(el => {
    el.removeAttribute("data-fit");
    el.style.removeProperty("--fit");
    const style = getComputedStyle(el);
    // On the compact home cards measure the same text box that must contain
    // the amount, rather than the range of its surrounding layout elements.
    const amount = el.closest("#t-ini #imini") && el.querySelector(".amount-text");
    const target = amount || el;
    const targetStyle = amount ? getComputedStyle(amount) : style;
    const available = target.clientWidth - parseFloat(targetStyle.paddingLeft) - parseFloat(targetStyle.paddingRight);
    const space = Math.max(1, available - (amount ? 2 : 0));
    const preferred = parseFloat(style.fontSize);
    const range = document.createRange();
    range.selectNodeContents(target);
    const widestLine = () => el.id==="home-journey-metrics"
      ?range.getBoundingClientRect().width
      :Math.max(0, ...Array.from(range.getClientRects(), rect => rect.width));
    let size = preferred;
    const width = widestLine();
    if (width > space) {
      size = Math.max(1, Math.floor(preferred * space / width));
      el.style.setProperty("--fit", size + "px");
      el.dataset.fit = "";
      while (widestLine() > space && size > 1) {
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
  try { localStorage.removeItem(K); localStorage.removeItem(K + "_bak"); } catch {}
}
const resetPanel=$("reset-confirmation"), resetWord=$("reset-word"), confirmReset=$("reset-confirm");
const resetDescriptions={
  activity:"Borrarás las jornadas, ingresos y gastos de moto y personales. Conservarás los saldos por cuenta, presupuesto, pagos marcados y ficha de la moto.",
  vehicle:"Borrarás la ficha, el odómetro, los documentos, las obligaciones, los mantenimientos y los repuestos. Conservarás los movimientos y saldos.",
  all:"Borrarás todos los movimientos, saldos, presupuestos, datos de la moto y ajustes."
};
$("reset-scope").onchange=()=>{
  resetPanel.hidden=true;
  resetWord.value="";
  confirmReset.disabled=true;
  $("reset-result").textContent="";
};
function activityCashCutover(){
  const day=motoDay();
  const month=day.slice(0,7);
  const available=openingBalance(month)+calc([month+"-01",day,1]).cashMovement;
  const legacyDebits=expenseLegacyDebitTotal();
  return {month,available,legacyDebits};
}
function activityResetImpact(cut){
  return " Disponible antes y después: "+cop(cut.available)+". Se guardará como saldo inicial de corte de este mes."+
    (cut.legacyDebits?" El cuadre dejará de descontar "+cop(cut.legacyDebits)+" en débitos anteriores de los gastos que se borrarán.":"");
}
let pendingResetCashSignature="";
function resetSnapshot(scope,current,reading=null,cut=scope==="activity"?activityCashCutover():null){
  const clearedAt=Date.now();
  const zero={soat:0,tec:0,imp:0,seg:0};
  if(scope==="all") return {s:{},d:[],g:[],p27:zero,clearedAt};
  if(scope==="activity") {
    const currentDueHistory=current.b?.monthlyDueHistory?.[cut.month];
    const next={...current,d:[],g:[],k:{},x:{},b:{...current.b,e:[],
      monthlyDueFrom:cut.month,monthlyDueHistory:currentDueHistory?{[cut.month]:currentDueHistory}:{}},
      openingBalances:{...current.openingBalances,[cut.month]:cut.available}};
    if(Number.isFinite(reading)) {
      next.mo={...current.mo,km:reading};
      next.odo={value:reading,date:motoDay(),km:0};
    }
    return next;
  }
  if(scope!=="vehicle") throw Error("Selección inválida");
  const next={...current,clearedAt,mo:{},doc:{},ob:{...zero},p27:zero,m:[],t:[],iv:{},cx:[],pc:{},dp:{}};
  delete next.odo;
  for(const key of Object.keys(next)) if(key.startsWith("vehicle")) delete next[key];
  next.b={...current.b,occurrenceMarks:(current.b?.occurrenceMarks||[]).filter(mark=>mark.kind!=="vehicle")};
  return next;
}
$("reset-data").onclick=()=>{
  $("reset-result").textContent="";
  const scope=$("reset-scope").value;
  const cut=scope==="activity"?activityCashCutover():null;
  pendingResetCashSignature=JSON.stringify(cut);
  $("reset-warning").textContent=resetDescriptions[scope]+(cut?activityResetImpact(cut):"")+
    " Se aplicará a "+(cloudUser&&!portable?"tu cuenta y sus dispositivos sincronizados.":"los datos de este dispositivo.");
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
  const blocked=cacheWriteBlock();
  if(blocked){result.textContent=blocked;statusText(blocked,"conflict");return;}
  const scope=$("reset-scope").value;
  const cut=scope==="activity"?activityCashCutover():null;
  if(JSON.stringify(cut)!==pendingResetCashSignature){
    $("reset-data").click();
    result.textContent="El Disponible cambió. Revisa el nuevo importe antes de confirmar.";
    return;
  }
  const empty = resetSnapshot(scope,S,scope==="activity"?odometerValue():null,cut);
  busy = true;
  document.body.inert = true;
  try {
    if (!portable && cloudUser) {
      const saved = await writeAccount(empty);
      if (!saved) { markConflict(); result.textContent = "Revisa las versiones antes de limpiar los datos."; return; }
      revision = saved.version;
      // The confirmed write is authoritative even when this browser cannot cache it.
      dirty=false;
      displayData(empty,{preserveJourney:scope==="vehicle"});
      cloudCopyConfirmed=true;
      if (!persist()) statusText("Datos borrados en la nube. No se pudo guardar la copia en este dispositivo.");
      else statusText("✓ Sincronizado con tu cuenta");
    } else {
      // Never delete the only prior copy before confirming that its replacement can be saved.
      if (!persistCache(JSON.stringify({revision:0,dirty:false,data:empty}))) throw Error("storage");
      dirty=false;
      displayData(empty,{preserveJourney:scope==="vehicle"});
      localStatus();
    }
    if(scope==="all"||scope==="activity"){
      window.MotoFormDrafts.clear("journey");window.MotoFormDrafts.clear("expense");
      clearExpenseForm("moto");
    }
    resetPanel.hidden = true;
    resetWord.value = "";
    confirmReset.disabled = true;
    result.textContent="Datos limpiados según el alcance elegido.";
  } catch {
    result.textContent = "No se pudo confirmar la limpieza. Revisa la conexión y el almacenamiento del navegador.";
  } finally {
    busy = false;
    document.body.inert = false;
  }
};

function downloadDataFile(body,type,name){
  const link=document.createElement("a"), url=URL.createObjectURL(new Blob([body],{type}));
  link.href=url;link.download=name;
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}
function downloadJSON(){
  try {downloadDataFile(JSON.stringify(S),"application/json;charset=utf-8","Mi-Moto-respaldo-"+motoDay()+".json");}
  catch {msg("No se pudo descargar la copia. También puedes usar «Copiar mis datos».");}
}
function downloadRecovery(){
  try{
    const take=ids=>Object.fromEntries(ids.map(id=>{
      const field=$(id);
      return [id,field?.type==="checkbox"?Boolean(field.checked):field?.value??""];
    }));
    const drafts={
      jornada:{...take(["f","km","h","xo","shift-start-1","shift-end-1","shift-start-2","shift-end-2",...Array.from(document.querySelectorAll("#approws input[id^='i_']"),input=>input.id)]),
        bonosPorApp:Object.fromEntries(journeyAppBonuses),
        bonoEnEdicion:activeBonusKind?{app:activeBonusApp,tipo:activeBonusKind,valor:$("bonus-amount").value,incluido:$("bonus-included").checked}:null},
      gasto:take(["gt","gf","gc","gv","expense-note","expense-wallet","expense-budget-next"]),
      saldos:Object.fromEntries(Array.from(document.querySelectorAll(".wallet-inline-amount"),input=>[input.dataset.walletKey,input.value])),
      saldoInicial:take(["opening-month","opening-amount"])
    };
    downloadDataFile(JSON.stringify({datosVisibles:S,borradores:drafts},null,2),"text/plain;charset=utf-8","Mi-Moto-recuperacion-"+motoDay()+".txt");
    msg("Copia de recuperación descargada. Los borradores no se restauran automáticamente.");
  }catch{msg("No se pudo descargar la copia de recuperación. Conserva los datos antes de recargar.");}
}
const exportBox=$("export-full").parentElement;
const jsonButton=document.createElement("button");
jsonButton.id="export-json";jsonButton.className="sec";jsonButton.type="button";
jsonButton.textContent="Descargar respaldo JSON";
jsonButton.onclick=downloadJSON;
exportBox.prepend(jsonButton);
exportBox.querySelector("p").textContent="El respaldo JSON se descarga sin internet. El HTML también puede descargarse sin conexión si la plantilla de esta versión ya está disponible. Los archivos con datos son privados.";
const importBox=$("imp");
const importLabel=document.createElement("label"), importFile=document.createElement("input");
importFile.id="backup-json-file";importFile.type="file";importFile.accept=".json,application/json";
importLabel.htmlFor=importFile.id;importLabel.textContent="O elige un respaldo JSON";
importBox.after(importLabel,importFile);
importFile.onchange=async()=>{
  const status=$("backup-import-status"), f=importFile.files?.[0], scope=cacheKey;
  if(!f)return;
  try{
    if(f.size>15000000)throw Error("El respaldo supera el límite de 15 MB.");
    const contents=await f.text();
    if(cacheKey!==scope)return;
    importBox.value=contents;
    status.textContent="Archivo cargado en el formulario. Pulsa Restaurar para validarlo.";
  }catch(error){status.textContent=f.size>15000000?"El respaldo supera el límite de 15 MB.":"No se pudo leer el archivo seleccionado.";}
  finally {importFile.value="";}
};
const portableTemplateMarker='<script id="portable-data" type="application/json">null</script>';
const portableRootMarker='<html lang="es" data-portable>';
const portableRelease=document.querySelector('meta[name="release"]')?.content||"";
const portableCacheName="moto-portable-template-v1";
let templateMemory=null, templateJob=null;
function validPortableTemplate(template){
  return template.includes(portableTemplateMarker)&&template.includes(portableRootMarker)&&
    template.includes('<meta name="release" content="'+portableRelease+'">');
}
async function getPortableTemplate(){
  if(templateMemory)return templateMemory;
  if(templateJob)return templateJob;
  if(portable||!portableRelease)throw Error("template");
  const key="/cuentas-portatil.html?v="+encodeURIComponent(portableRelease);
  templateJob=(async()=>{
    const cache=await (window.caches?.open(portableCacheName)??Promise.resolve(null)).catch(()=>null);
    const stored=await cache?.match(key).catch(()=>null);
    if(stored){
      const template=await stored.text();
      if(validPortableTemplate(template)){
        templateMemory=template;return template;
      }
    }
    if(!navigator.onLine)throw Error("offline-template");
    const response=await fetch(key,{cache:"no-store",credentials:"same-origin"});
    if(!response.ok)throw Error("template");
    const cacheCopy=response.clone(),template=await response.text();
    if(!validPortableTemplate(template))throw Error("template");
    templateMemory=template;
    if(cache){
      await cache.put(key,cacheCopy).catch(()=>{});
      // Keep compatible old templates for other open tabs, without accumulating indefinitely.
      const keys=await cache.keys().catch(()=>[]);
      for(const request of keys.slice(0,Math.max(0,keys.length-3))){
        if(new URL(request.url).searchParams.get("v")!==portableRelease)await cache.delete(request).catch(()=>{});
      }
    }
    return template;
  })().finally(()=>{templateJob=null;});
  return templateJob;
}
function warmPortableTemplate(){
  if(!portable&&navigator.onLine)void getPortableTemplate().catch(()=>{});
}
window.addEventListener("online",warmPortableTemplate);
if(!portable)setTimeout(warmPortableTemplate,4000);
async function downloadPortable(includeData,data=S) {
  const json=includeData?JSON.stringify(data).replace(/</g,"\\u003c"):"null";
  const scope=cacheKey;
  try{
    const template=await getPortableTemplate();
    if(cacheKey!==scope)return;
    const html=template.replace(portableRootMarker,()=>'<html lang="es" data-portable="'+crypto.randomUUID()+'">')
      .replace(portableTemplateMarker,()=>'<script id="portable-data" type="application/json">'+json+'</script>');
    downloadDataFile(html,"text/html;charset=utf-8","Cuentas-de-moto-"+(includeData?"con-datos-"+motoDay():"sin-datos")+".html");
  }catch{msg("No hay una plantilla HTML disponible. Puedes descargar el respaldo JSON sin internet.");}
}
$("export-full").onclick = () => downloadPortable(true);
$("export-empty").onclick = () => downloadPortable(false);
