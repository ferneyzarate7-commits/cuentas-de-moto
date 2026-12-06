const walletSource = $("wallet-source");
const walletAmount = $("wallet-amount");
const walletName = $("wallet-name");
const walletForm = $("wallet-form");
const walletList = $("wallet-list");
const walletEdits = new WeakMap();
let walletListSignature;
let walletAvailable = 0;
let walletDraft = false;
const walletKey = name => name.trim().toLocaleLowerCase("es-CO");
const walletAccounts = () => Array.isArray(S.wallets) ? S.wallets : [];
const walletAmountError = "Escribe un saldo en pesos enteros, por ejemplo -25.000 o 25.000.";

function signedWalletPesos(value) {
  const match = /^([-+−]?)\$?\s*(\d+|\d{1,3}(?:\.\d{3})+)$/.exec(String(value).trim());
  if (!match) return null;
  const magnitude = Number(match[2].replaceAll(".", ""));
  if (!Number.isSafeInteger(magnitude)) return null;
  return magnitude && /^[-−]$/.test(match[1]) ? -magnitude : magnitude;
}

walletAmount.removeAttribute("data-pesos");
const walletSign = document.createElement("button");
walletSign.type = "button";
walletSign.id = "wallet-amount-sign";
walletSign.className = "sec";
walletSign.textContent = "Cambiar signo (+/−)";
const walletAmountHint = document.createElement("small");
walletAmountHint.id = "wallet-amount-hint";
walletAmountHint.className = "mute";
walletAmountHint.textContent = "Admite saldos positivos y negativos.";
walletAmount.before(walletAmountHint);
walletAmount.after(walletSign);
walletAmount.setAttribute("aria-describedby", walletAmountHint.id);
$("wallet-inline-note").textContent = "Toca un saldo para editarlo. Usa «−» si es negativo. Se guarda al salir del campo.";

walletSign.onclick = () => {
  const raw = walletAmount.value.trim();
  walletAmount.value = /^[-−]/.test(raw) ? raw.slice(1) : "-" + raw.replace(/^\+/, "");
  walletAmount.dispatchEvent(new Event("input", {bubbles:true}));
  walletAmount.focus();
  walletAmount.setSelectionRange(walletAmount.value.length, walletAmount.value.length);
};


function selectWallet() {
  walletDraft = false;
  const option = walletSource.selectedOptions[0];
  const custom = option?.value === "";
  $("wallet-custom").hidden = !custom;
  walletName.required = custom;
  walletName.value = "";
  const account = walletAccounts().find(a => walletKey(a.name) === walletKey(option?.value || ""));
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
    walletList.innerHTML = accounts.length ? '<ul class="wallet-accounts" role="list">'+accounts.map((a, i) =>
      '<li class="wallet-account"><label for="wallet-balance-' + i + '">' + esc(a.name) + '</label>' +
      '<input id="wallet-balance-' + i + '" class="wallet-inline-amount" data-wallet-key="' + esc(walletKey(a.name)) +
      '" inputmode="text" enterkeyhint="done" aria-describedby="wallet-inline-note" value="' + cop(a.balance) + '">' +
      '<button type="button" class="sec wallet-remove" data-remove="' + i + '" aria-label="Eliminar saldo de ' + esc(a.name) + '">' +
      '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 4v5m4-5v5"/></svg></button></li>').join("")+'</ul>' :
    '<p class="mute wallet-empty">Aún no hay cuentas con saldo registrado.</p>';
  }
  walletList.querySelectorAll(".wallet-inline-amount").forEach((field,i)=>{
    if (field !== document.activeElement) field.value = cop(accounts[i].balance);
    field.closest(".wallet-account").toggleAttribute("data-negative", accounts[i].balance < 0);
  });

  updateExpenseWallets();
  const previous = walletSource.value;
  const names = [...new Set([...accounts.map(a => a.name), "Efectivo", "Nequi", "BBVA", ...APPS]
    .map(walletKey))];
  const labels = [...accounts.map(a => a.name), "Efectivo", "Nequi", "BBVA", ...APPS];
  const initial = !walletSource.options.length;
  walletSource.replaceChildren(...names.map(key => {
    const label = labels.find(name => walletKey(name) === key);
    return new Option(label, label);
  }), new Option("Otra cuenta o app…", ""));
  if (!initial && [...walletSource.options].some(o => o.value === previous)) walletSource.value = previous;
  if (!walletDraft || initial || walletSource.value !== previous) selectWallet();
  requestAnimationFrame(() => { if (typeof scheduleFit === "function") scheduleFit(); });
}

walletSource.onchange = selectWallet;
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
  if (balance === null) {
    walletAmount.setCustomValidity(walletAmountError);
    return walletAmount.reportValidity();
  }
  const accounts = walletAccounts();
  const existing = accounts.find(a => walletKey(a.name) === walletKey(name));
  if (existing) existing.balance = balance;
  else accounts.push({name, balance});
  S.wallets = accounts;
  $("wallet-save-status").hidden=false;
  save(); renderIni();
  walletSource.value = existing?.name || name;
  selectWallet();
  $("wallet-editor").open = false;
};

const inlineAccount = field => walletAccounts().find(a => walletKey(a.name) === field.dataset.walletKey);
walletList.addEventListener("focusin", event => {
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
  if(balance===null){msg(walletAmountError);return;}
  if(balance===account.balance || balance===original) return;
  if(account.balance!==original){msg("El saldo cambió mientras editabas. Vuelve a escribirlo.");return;}
  account.balance=balance;
  field.value=cop(balance);
  field.closest(".wallet-account").toggleAttribute("data-negative", balance < 0);
  $("wallet-save-status").hidden=false;
  save();
  renderWalletSummary(walletAvailable);
  updateExpenseWallets();
  if(!walletDraft && walletKey(walletSource.value)===field.dataset.walletKey) walletAmount.value=cop(balance);
});

walletList.onclick = event => {
  const button = event.target.closest("button[data-remove]");
  if (!button) return;
  const index = Number(button.dataset.remove);
  const account = walletAccounts()[index];
  if (!account) return;
  const key=walletKey(account.name);
  if ([...S.g,...S.b.e].some(record=>record.wallet===key)) return msg("Esta cuenta está vinculada a gastos. Cambia su cuenta de pago antes de quitarla.");
  if (!confirm("¿Eliminar el saldo de " + account.name + " del cuadre?")) return;
  S.wallets.splice(index, 1);
  save(); renderIni(); selectWallet();
};

function refreshOpening() {
  const month = $("opening-month").value || iso(new Date()).slice(0,7);
  $("opening-month").value = month;
  renderMonthCaption("opening-month-text", month);
  const manual = Object.hasOwn(S.openingBalances || {}, month);
  $("opening-amount").value = cop(openingBalance(month));
  $("opening-origin").textContent = manual ? "Saldo confirmado para este mes." : "Calculado con el cierre anterior.";
  $("opening-auto").hidden = !manual;
}
$("opening-editor").ontoggle = () => { if ($("opening-editor").open) refreshOpening(); };
$("opening-month").onchange = refreshOpening;
$("opening-form").onsubmit = event => {
  event.preventDefault();
  const month = $("opening-month").value;
  const raw = $("opening-amount").value.trim();
  const amount = Number(raw.replace(/[$.]/g,""));
  if (!/^-?\$?(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(raw) || !Number.isSafeInteger(amount)) return msg("Escribe un saldo en pesos enteros");
  S.openingBalances = {...S.openingBalances, [month]:amount};
  save(); all(); refreshOpening(); msg("Saldo inicial confirmado");
};
$("opening-auto").onclick = () => {
  delete S.openingBalances[$("opening-month").value];
  save(); all(); refreshOpening(); msg("Saldo inicial recalculado");
};
