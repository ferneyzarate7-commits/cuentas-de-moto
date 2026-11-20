const walletSource = $("wallet-source");
const walletAmount = $("wallet-amount");
const walletName = $("wallet-name");
const walletForm = $("wallet-form");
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
  walletAmount.value = account ? String(account.balance) : "";
  walletAmount.setCustomValidity("");
  walletName.setCustomValidity("");
}

function renderWallet(available) {
  const accounts = walletAccounts();
  const total = accounts.reduce((sum, a) => sum + a.balance, 0);
  const expected = Math.round(available);
  const difference = total - expected;
  const gap = Math.abs(difference);
  const state = !accounts.length ? "⚪ Pendiente de registrar saldos"
    : gap === 0 ? "✅ Coincide exactamente"
    : gap <= 5000 ? "🔵 Coincide dentro del margen de $5.000"
    : "⚠️ No coincide";
  const detail = difference < 0 ? "Faltan en el saldo real" : difference > 0 ? "Sobran en el saldo real" : "Diferencia";
  const direction = difference < 0 ? "wallet-short" : difference > 0 ? "wallet-over" : "";
  $("wallet-summary").innerHTML = row("Dinero disponible del mes", cop(expected)) +
    row("Total real registrado", accounts.length ? cop(total) : "—") +
    (accounts.length ? row(detail, cop(difference), direction) : "") +
    '<p class="wallet-status ' + (accounts.length ? direction : '') + '">' + state + '</p>';

  $("wallet-list").innerHTML = accounts.map((a, i) =>
    '<div class="wallet-account"><strong>' + esc(a.name) + '</strong><b>' + cop(a.balance) +
    '</b><div><button type="button" class="x" data-edit="' + i + '">Editar</button> ' +
    '<button type="button" class="x" data-remove="' + i + '">Eliminar</button></div></div>').join("");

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
  const raw = walletAmount.value.trim();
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
  msg("Saldo guardado");
};

$("wallet-list").onclick = event => {
  const button = event.target.closest("button");
  if (!button) return;
  const editing = button.hasAttribute("data-edit");
  const index = Number(editing ? button.dataset.edit : button.dataset.remove);
  const account = walletAccounts()[index];
  if (!account) return;
  if (editing) {
    walletSource.value = account.name;
    selectWallet();
    walletAmount.focus();
    walletAmount.select();
  } else if (confirm("¿Eliminar el saldo de " + account.name + " del cuadre?")) {
    S.wallets.splice(index, 1);
    save(); renderIni(); selectWallet();
  }
};
