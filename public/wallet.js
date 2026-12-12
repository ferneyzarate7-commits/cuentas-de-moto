const walletSource = $("wallet-source");
const walletAmount = $("wallet-amount");
const walletName = $("wallet-name");
const walletForm = $("wallet-form");
const walletList = $("wallet-list");
const walletEdits = new WeakMap();
let walletListSignature;
let walletAvailable = 0;
let walletDraft = false;
let openingDraft = false;
let failedInlineEdit = null;
let failedRemoval = null;
const walletKey = name => name.trim().toLocaleLowerCase("es-CO");
// Keep walletKey stable: old expenses and preferences are linked to its exact spelling.
const walletAccounts = () => Array.isArray(S.wallets) ? S.wallets : [];
const walletComparable = name => walletKey(name.normalize("NFC")).normalize("NFC");
function walletPeers(name,accounts=walletAccounts()) {
  const target=walletComparable(name);
  return accounts.filter(account=>walletComparable(account.name)===target);
}
function walletChoiceLabel(account,accounts=walletAccounts()) {
  const alternatives=walletPeers(account.name,accounts);
  if(alternatives.length<2)return account.name;
  const exact=alternatives.indexOf(account);
  const index=exact>=0?exact:alternatives.findIndex(a=>walletKey(a.name)===walletKey(account.name));
  return account.name+" · cuenta "+(index+1);
}
function singleWalletByKey(key,accounts=walletAccounts()){
  const matches=accounts.filter(a=>walletKey(a.name)===key);
  return matches.length===1?matches[0]:null;
}
const walletAmountError = "Escribe un saldo en pesos enteros, sin valores negativos. Ejemplo: 25.000.";

function signedWalletPesos(value) {
  const match = /^([-+−]?)\$?\s*(\d+|\d{1,3}(?:\.\d{3})+)$/.exec(String(value).trim());
  if (!match) return null;
  const magnitude = Number(match[2].replaceAll(".", ""));
  if (!Number.isSafeInteger(magnitude)) return null;
  return magnitude && /^[-−]$/.test(match[1]) ? -magnitude : magnitude;
}

walletAmount.removeAttribute("data-pesos");
$("opening-amount").removeAttribute("data-pesos");

const walletRecovery=document.createElement("div");
walletRecovery.className="wallet-recovery";
walletRecovery.hidden=true;
walletRecovery.innerHTML='<p class="mute" id="wallet-recovery-message" role="alert"></p><button type="button" id="wallet-retry" class="sec" hidden>Reintentar</button>';
$("wallet-save-status").after(walletRecovery);
const walletRetry=$("wallet-retry"), walletRecoveryText=$("wallet-recovery-message");
let retryWalletAction=null;
function walletError(message="", retry=null){
  walletRecovery.hidden=!message;
  walletRecoveryText.textContent=message;
  retryWalletAction=retry;
  walletRetry.hidden=!retry;
  if(message)$("wallet-save-status").hidden=true;
}
walletRetry.onclick=()=>retryWalletAction?.();
function saveWalletCandidate(changes){
  const previous=S;
  walletError();
  // Nothing in the rendered ledger changes before the candidate is durable.
  S={...previous,...changes};
  $("wallet-save-status").hidden=false;
  if(save({requireLocal:true}))return true;
  S=previous;
  $("wallet-save-status").hidden=true;
  return false;
}
function clearWalletDrafts(){
  failedInlineEdit=null;failedRemoval=null; walletDraft=false;openingDraft=false;
  walletError(); $("wallet-save-status").hidden=true;
}
window.MotoWalletDrafts=Object.freeze({clear:clearWalletDrafts});

function selectWallet() {
  walletDraft = false;
  const option = walletSource.selectedOptions[0];
  const custom = option?.value === "";
  $("wallet-custom").hidden = !custom;
  walletName.required = custom;
  walletName.value = "";
  const account = singleWalletByKey(walletKey(option?.value || ""));
  walletAmount.value = account ? cop(account.balance) : "";
  walletAmount.setCustomValidity("");
  walletName.setCustomValidity("");
}

function renderWalletSummary(available) {
  const accounts = walletAccounts();
  const total = accounts.reduce((sum, a) => sum + a.balance, 0);
  const legacyDebits=expenseLegacyDebitTotal();
  const expected = Math.round(available-legacyDebits);
  const difference = total - expected;
  const gap = Math.abs(difference);
  const label = difference < 0 ? "Falta dinero" : difference > 0 ? "Sobra dinero" : "Diferencia";
  const direction = difference < 0 ? "wallet-short" : difference > 0 ? "wallet-over" : "";
  const metric=(title,value,style="")=>'<div class="wallet-metric '+style+'"><strong>'+title+'</strong><b>'+value+'</b></div>';
  $("wallet-summary").innerHTML =
    metric("Según la app",cop(expected)) +
    metric("Total real",accounts.length ? cop(total) : "—") +
    metric(label,accounts.length ? cop(gap) : "—",direction+(accounts.length && gap>5000 ? " outside-margin" : ""));
  const legacyNote=$("wallet-legacy-debit-note");
  legacyNote.hidden=!legacyDebits;
  legacyNote.textContent=legacyDebits ? "El cuadre incluye "+cop(legacyDebits)+" que ya se descontaron. Confirma la fecha real en Movimientos." : "";

}

function renderWallet(available) {
  walletAvailable = available;
  renderWalletSummary(available);
  const accounts = walletAccounts();
  const signature = JSON.stringify(accounts.map(a=>a.name));
  $("wallet-inline-note").hidden = !accounts.length;
  if (signature !== walletListSignature) {
    walletListSignature = signature;
    $("wallet-name-reveal").hidden = true;
    $("wallet-name-reveal").replaceChildren();
    walletList.innerHTML = accounts.length ? '<ul class="wallet-accounts" role="list">'+accounts.map((a, i) =>
      '<li class="wallet-account"><button type="button" class="wallet-name-button" aria-controls="wallet-name-reveal" aria-pressed="false">' + esc(walletChoiceLabel(a,accounts)) + '</button>' +
      '<input id="wallet-balance-' + i + '" class="wallet-inline-amount" data-wallet-key="' + esc(walletKey(a.name)) +
      '" inputmode="numeric" enterkeyhint="done" aria-label="Saldo de ' + esc(walletChoiceLabel(a,accounts)) + '" aria-describedby="wallet-inline-note" value="' + cop(a.balance) + '">' +
      '</li>').join("")+'</ul>' :
    '<p class="mute wallet-empty">Aún no hay cuentas con saldo registrado.</p>';
    $("wallet-manage").hidden=!accounts.length;
    $("wallet-remove-list").innerHTML=accounts.map((a,i)=>
      '<li><span>'+esc(walletChoiceLabel(a,accounts))+'</span><button type="button" class="sec wallet-remove" data-remove="'+i+
      '" aria-label="Eliminar saldo de '+esc(walletChoiceLabel(a,accounts))+'">Retirar</button></li>').join("");
  }
  walletList.querySelectorAll(".wallet-inline-amount").forEach((field,i)=>{
    if (field !== document.activeElement) field.value = cop(accounts[i].balance);
    field.closest(".wallet-account").toggleAttribute("data-negative", accounts[i].balance < 0);
  });

  updateExpenseWallets();
  const previous = walletSource.value;
  const initial = !walletSource.options.length;
  const presets=[...new Set(["Efectivo", "Nequi", "BBVA", ...APPS])].filter(name=>!walletPeers(name,accounts).length);
  walletSource.replaceChildren(...accounts.map(account=>new Option(walletChoiceLabel(account,accounts),account.name)),
    ...presets.map(name=>new Option(name,name)),new Option("Otra cuenta o app…", ""));
  if (!initial && [...walletSource.options].some(o => o.value === previous)) walletSource.value = previous;
  if (!walletDraft || initial || walletSource.value !== previous) selectWallet();
  requestAnimationFrame(() => { if (typeof scheduleFit === "function") scheduleFit(); });
}

walletSource.onchange = () => { walletError(); selectWallet(); };
walletAmount.oninput = () => { walletDraft = true; walletAmount.setCustomValidity(""); };
walletName.oninput = () => { walletDraft = true; walletName.setCustomValidity(""); };
walletForm.onsubmit = event => {
  event.preventDefault();
  const name = walletSource.value || walletName.value.trim();
  const balance = signedWalletPesos(walletAmount.value);
  if (!name) {
    walletName.setCustomValidity("Escribe el nombre de la cuenta.");
    return walletName.reportValidity();
  }
  if (balance === null || balance<0) {
    walletAmount.setCustomValidity(walletAmountError);
    return walletAmount.reportValidity();
  }
  const accounts = walletAccounts().map(a=>({...a}));
  const equivalents=walletPeers(name,accounts);
  if(!walletSource.value && equivalents.length){
    walletName.setCustomValidity(equivalents.length===1
      ?"Ya existe esta cuenta. Elígela en la lista para editar su saldo."
      :"Hay cuentas con ese nombre. Elige la cuenta numerada que quieres editar.");
    walletName.reportValidity();
    return walletError(walletName.validationMessage);
  }
  const existing = singleWalletByKey(walletKey(name),accounts);
  if(!existing && equivalents.length)return walletError("No se puede distinguir esta cuenta con los datos guardados. No se cambió ningún saldo.");
  if (existing) existing.balance = balance;
  else accounts.push({name, balance});
  if(!saveWalletCandidate({wallets:accounts})){
    walletDraft=true;
    walletError("No se guardó el saldo. La cifra anterior y tu edición se conservan.",()=>walletForm.requestSubmit());
    return;
  }
  renderIni();
  walletSource.value = existing?.name || name;
  selectWallet();
  $("wallet-editor").open = false;
};

const inlineAccount = field => singleWalletByKey(field.dataset.walletKey);
function showWalletAccount(card){
  const name = card?.querySelector(".wallet-name-button");
  if(!name)return;
  const panel=$("wallet-name-reveal");
  if(name.getAttribute("aria-pressed")==="true"&&!panel.hidden)return;
  walletList.querySelectorAll(".wallet-name-button").forEach(item=>item.setAttribute("aria-pressed",String(item===name)));
  const caption=document.createElement("span"),fullName=document.createElement("strong");
  caption.textContent="Cuenta seleccionada";
  fullName.textContent=name.textContent;
  panel.hidden=false;
  panel.replaceChildren(caption,fullName);
}
walletList.addEventListener("click", event=>{
  if(event.target.closest(".wallet-name-button"))showWalletAccount(event.target.closest(".wallet-account"));
});
walletList.addEventListener("focusin", event => {
  if(event.target.matches(".wallet-name-button, .wallet-inline-amount"))showWalletAccount(event.target.closest(".wallet-account"));
  const field=event.target;
  if(!field.matches(".wallet-inline-amount")) return;
  walletEdits.set(field,inlineAccount(field)?.balance);
});
walletList.addEventListener("keydown", event => {
  const field=event.target;
  if(!field.matches(".wallet-inline-amount") || event.isComposing) return;
  if(event.key==="Enter"){
    event.preventDefault();
    field.blur();
  } else if(event.key==="Escape"){
    event.preventDefault();
    field.value=cop(inlineAccount(field)?.balance);
    walletEdits.delete(field);
    field.blur();
  }
});
walletList.addEventListener("focusout", event => {
  const field=event.target;
  if(!field.matches(".wallet-inline-amount")) return;
  const account=inlineAccount(field), original=walletEdits.get(field);
  walletEdits.delete(field);
  if(!account) return;
  const raw=field.value.trim();
  const balance=signedWalletPesos(raw);
  field.value=cop(account.balance);
  requestAnimationFrame(() => { if (typeof scheduleFit === "function") scheduleFit(); });
  if(!raw || raw==="$" || raw==="-" || raw==="-$"){return;}
  if(balance===null || balance<0){msg(walletAmountError);return;}
  if(balance===account.balance || balance===original) return;
  if(account.balance!==original){msg("El saldo cambió mientras editabas. Vuelve a escribirlo.");return;}
  applyInlineWalletEdit({key:field.dataset.walletKey,name:account.name,previous:account.balance,balance});
});
function applyInlineWalletEdit(draft){
  const account=singleWalletByKey(draft.key);
  if(!account || account.balance!==draft.previous){
    failedInlineEdit=null;
    return walletError("La cuenta cambió. Revisa el saldo actual antes de volver a editar.");
  }
  const wallets=walletAccounts().map(a=>walletKey(a.name)===draft.key?{...a,balance:draft.balance}:a);
  if(!saveWalletCandidate({wallets})){
    failedInlineEdit=draft;
    return walletError("No se guardó "+cop(draft.balance)+" en "+draft.name+". Se conserva el saldo anterior.",()=>{
      if(failedInlineEdit===draft) applyInlineWalletEdit(draft);
    });
  }
  failedInlineEdit=null;
  renderWallet(walletAvailable);
}

$("wallet-remove-list").onclick = event => {
  const button = event.target.closest("button[data-remove]");
  if (!button) return;
  const index = Number(button.dataset.remove);
  const account = walletAccounts()[index];
  if (!account) return;
  const key=walletKey(account.name);
  removeWallet({key,name:account.name,previous:account.balance});
};
function removeWallet(draft){
  const account=singleWalletByKey(draft.key);
  if(!account||account.balance!==draft.previous){
    failedRemoval=null;
    return walletError("La cuenta cambió. Selecciónala de nuevo si quieres quitarla.");
  }
  if ([...S.g,...S.b.e].some(record=>record.wallet===draft.key)) return walletError("Esta cuenta está vinculada a gastos. Cambia su cuenta de pago antes de quitarla.");
  if (!confirm("¿Eliminar el saldo de " + account.name + " del cuadre?")) return;
  if(!saveWalletCandidate({wallets:walletAccounts().filter(a=>walletKey(a.name)!==draft.key)})){
    failedRemoval=draft;
    return walletError("No se eliminó la cuenta. Sigue en el cuadre.",()=>{
      if(failedRemoval===draft)removeWallet(draft);
    });
  }
  failedRemoval=null;
  renderIni();
  selectWallet();
}

function refreshOpening() {
  const month = $("opening-month").value || motoDay().slice(0,7);
  $("opening-month").value = month;
  renderMonthCaption("opening-month-text", month);
  const manual = Object.hasOwn(S.openingBalances || {}, month);
  if(!openingDraft)$("opening-amount").value = cop(openingBalance(month));
  $("opening-origin").textContent = manual ? "Saldo confirmado para este mes." : "Calculado con el cierre anterior.";
  $("opening-auto").hidden = !manual;
}
$("opening-editor").ontoggle = () => { if ($("opening-editor").open) refreshOpening(); };
$("opening-amount").addEventListener("input",()=>{openingDraft=true;});
$("opening-month").onchange = () => {openingDraft=false;walletError();refreshOpening();};
$("opening-form").onsubmit = event => {
  event.preventDefault();
  const month = $("opening-month").value;
  const raw = $("opening-amount").value.trim(), amount=signedWalletPesos(raw);
  if (!/^\d{4}-(?:0[1-9]|1[0-2])$/.test(month)) return walletError("Selecciona un mes válido.");
  if (amount===null) return walletError("Escribe un saldo en pesos enteros, por ejemplo 25.000.");
  $("opening-amount").value=cop(amount);
  if(!saveWalletCandidate({openingBalances:{...S.openingBalances, [month]:amount}})){
    openingDraft=true;
    return walletError("No se guardó el saldo inicial. Tu importe sigue en el formulario.",()=>$("opening-form").requestSubmit());
  }
  openingDraft=false;
  all(); refreshOpening(); msg("Saldo inicial confirmado");
};
$("opening-auto").onclick = () => {
  const month=$("opening-month").value;
  const openingBalances={...S.openingBalances};
  delete openingBalances[month];
  if(!saveWalletCandidate({openingBalances})){
    return walletError("No se pudo usar el cierre anterior. Se conserva el saldo inicial.",()=>{
      if($("opening-month").value===month)$("opening-auto").click();
    });
  }
  openingDraft=false;
  all(); refreshOpening(); msg("Saldo inicial recalculado");
};
