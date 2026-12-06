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
  const expected = Math.round(available);
  const difference = total - expected;
  const gap = Math.abs(difference);
  const label = difference < 0 ? "Falta dinero" : difference > 0 ? "Sobra dinero" : "Diferencia";
  const direction = difference < 0 ? "wallet-short" : difference > 0 ? "wallet-over" : "";
  const metric=(title,value,style="")=>'<div class="wallet-metric '+style+'"><strong>'+title+'</strong><b>'+value+'</b></div>';
  $("wallet-summary").innerHTML =
    metric("Según la app",cop(expected)) +
    metric("Total real",accounts.length ? cop(total) : "—") +
    metric(label,accounts.length ? cop(gap) : "—",direction+(accounts.length && gap>5000 ? " outside-margin" : ""));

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
      '" inputmode="numeric" enterkeyhint="done" aria-describedby="wallet-inline-note" value="' + cop(a.balance) + '">' +
      '<details class="wallet-row-menu" name="wallet-account-actions"><summary aria-label="Acciones para '+esc(a.name)+'">' +
      '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20"><circle cx="4" cy="10" r="1.55"/>' +
      '<circle cx="10" cy="10" r="1.55"/><circle cx="16" cy="10" r="1.55"/></svg></summary>' +
      '<div class="wallet-row-actions"><button type="button" class="sec" data-edit="' + i + '">Editar saldo</button>' +
      '<button type="button" class="sec" data-remove="' + i + '">Eliminar saldo</button></div></details></li>').join("")+'</ul>' :
      '<p class="mute wallet-empty">Aún no hay cuentas con saldo registrado.</p>';
  }
  walletList.querySelectorAll(".wallet-inline-amount").forEach((field,i)=>{
    if (field !== document.activeElement) field.value = cop(accounts[i].balance);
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
}

walletSource.onchange = selectWallet;
walletAmount.oninput = () => { walletDraft = true; walletAmount.setCustomValidity(""); };
walletName.oninput = () => { walletDraft = true; walletName.setCustomValidity(""); };
walletForm.onsubmit = event => {
  event.preventDefault();
  const name = walletSource.value || walletName.value.trim();
  const raw = walletAmount.value.trim().replace(/^\$/, "");
  const balance = Number(raw.replaceAll(".", ""));
  if (!name) {
    walletName.setCustomValidity("Escribe el nombre de la cuenta.");
    return walletName.reportValidity();
  }
  if (!/^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(raw) || !Number.isSafeInteger(balance)) {
    walletAmount.setCustomValidity("Escribe pesos enteros, por ejemplo 12000000 o 12.000.000.");
    return walletAmount.reportValidity();
  }
  const accounts = walletAccounts();
  const existing = accounts.find(a => walletKey(a.name) === walletKey(name));
  if (existing) existing.balance = balance;
  else accounts.push({name, balance});
  S.wallets = accounts;
  save(); renderIni();
  walletSource.value = existing?.name || name;
  selectWallet();
  $("wallet-editor").open = false;
  msg("Saldo guardado");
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
  const magnitude=positivePesos(raw.replace(/^-/,""));
  const balance=magnitude===null ? null : (raw.startsWith("-") ? -magnitude : magnitude);
  field.value=cop(account.balance);
  if(!raw || raw==="$" || raw==="-" || raw==="-$"){return;}
  if(balance===null){msg("Escribe un saldo en pesos enteros.");return;}
  if(balance===account.balance || balance===original) return;
  if(account.balance!==original){msg("El saldo cambió mientras editabas. Vuelve a escribirlo.");return;}
  account.balance=balance;
  field.value=cop(balance);
  const saved=save();
  renderWalletSummary(walletAvailable);
  updateExpenseWallets();
  if(!walletDraft && walletKey(walletSource.value)===field.dataset.walletKey) walletAmount.value=cop(balance);
  if(saved) msg("Saldo actualizado");
});

$("wallet-list").onclick = event => {
  const button = event.target.closest("button");
  if (!button) return;
  const editing = button.hasAttribute("data-edit");
  const index = Number(editing ? button.dataset.edit : button.dataset.remove);
  const account = walletAccounts()[index];
  if (!account) return;
  if (editing) {
    const field=button.closest(".wallet-account").querySelector(".wallet-inline-amount");
    button.closest(".wallet-row-menu").open = false;
    field.focus();
    field.select();
  } else {
    const key=walletKey(account.name);
    if ([...S.g,...S.b.e].some(record=>record.wallet===key)) return msg("Esta cuenta está vinculada a gastos. Cambia su cuenta de pago antes de quitarla.");
    if (!confirm("¿Eliminar el saldo de " + account.name + " del cuadre?")) return;
    S.wallets.splice(index, 1);
    save(); renderIni(); selectWallet();
  }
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
