let editingExpense = null;

function motoGroup(category) {
  if (S.gKinds && Object.hasOwn(S.gKinds, category)) return S.gKinds[category];
  if (category === "Gasolina") return "fuel";
  if (category === "Gastos fijos") return "fixed";
  return MC.includes(category) ? "maintenance" : "other";
}

function maintenanceExpenseCategory() {
  return S.gc.find(category => category === "Mantenimiento" && motoGroup(category) === "maintenance")
    || S.gc.find(category => motoGroup(category) === "maintenance")
    || "Mantenimiento";
}

function expenseRecords(type) {
  return type === "personal" ? S.b.e : S.g;
}

function expenseCategories(type) {
  return type === "personal" ? Object.keys(S.b.cat) : S.gc;
}

function expenseOption(category) {
  return '<option value="' + esc(category) + '">' + esc(category) + '</option>';
}

function expenseBudgetMonth(record) {
  return record.budgetMonth || record.f.slice(0, 7);
}

function nextExpenseBudgetMonth(day) {
  const [year, month] = day.split("-").map(Number);
  return iso(new Date(year, month, 1)).slice(0, 7);
}

function showCategoryBalance() {
  const output = $("category-balance");
  const day = $("gf").value || iso(new Date());
  const month = $("expense-budget-next").checked ? nextExpenseBudgetMonth(day) : day.slice(0,7);
  const category = $("gc").value;
  renderMonthCaption("expense-budget-caption", month);
  output.hidden = $("gt").value !== "personal" || !month || !category;
  if (output.hidden) return;
  const budget = S.b.cat[category];
  if (!(budget > 0)) { output.textContent = "Sin presupuesto mensual"; return; }
  const spent = S.b.e.reduce((sum, record) =>
    record.c === category && expenseBudgetMonth(record) === month ? sum + record.v : sum, 0);
  const remaining = budget - spent;
  output.textContent = remaining < 0 ? "Excedido por " + cop(-remaining) : "Quedan " + cop(remaining);
}
$("gc").addEventListener("change", showCategoryBalance);
$("expense-budget-next").addEventListener("change", showCategoryBalance);
$("gf").addEventListener("input", showCategoryBalance);
$("gf").addEventListener("change", showCategoryBalance);

function refreshExpenseFields(preferred = $("gc").value) {
  const type = $("gt").value;
  $("expense-budget-field").hidden = type !== "personal";
  const categories = [...expenseCategories(type)];
  if (editingExpense?.type === type) {
    const previous = expenseRecords(type).find(record => record.id === editingExpense.id)?.c;
    if (previous && !categories.includes(previous)) categories.push(previous);
  }
  $("gc").innerHTML = categories.map(expenseOption).join("");
  if (categories.includes(preferred)) $("gc").value = preferred;
  showCategoryBalance();
}

function updateExpenseWallets(selected = $("expense-wallet").value) {
  const field=$("expense-wallet");
  field.replaceChildren(new Option("Sin asignar", ""), ...walletAccounts().map(account=>
    new Option(account.name+" · "+cop(account.balance),walletKey(account.name))));
  if ([...field.options].some(option=>option.value===selected)) field.value=selected;
}

function applyExpenseWalletChange(previous, next) {
  // Save the updated balances with the expense in the same account snapshot.
  for (const account of walletAccounts()) {
    const key=walletKey(account.name);
    const refund=previous?.wallet===key ? previous.v : 0;
    const charge=next?.wallet===key ? next.v : 0;
    account.balance+=refund-charge;
  }
}

function removeLinkedMotoExpense(id, flag) {
  S.g=S.g.filter(record=>{
    if (record.id!==id || !record[flag]) return true;
    applyExpenseWalletChange(record);
    return false;
  });
}

function renderGC() {
  refreshExpenseFields();
  $("gcl").innerHTML = S.gc.map((name, index) =>
    '<div class="brow category-row"><input value="' + esc(name) + '" aria-label="Categoría ' + esc(name) + '">' +
    '<button class="x" data-index="' + index + '" data-action="save">Guardar</button>' +
    '<button class="x" data-index="' + index + '" data-action="delete">Quitar</button></div>'
  ).join("");
}

$("gca").onclick = function() {
  const name = $("gcn").value.trim();
  if (!name || S.gc.includes(name)) return msg("Escribe un nombre de categoría nuevo");
  S.gc.push(name);
  $("gcn").value = "";
  save();
  renderGC();
  renderHist();
  msg("Categoría agregada");
};

$("gcl").onclick = function(event) {
  const button = event.target.closest("button[data-index]");
  if (!button) return;
  const index = Number(button.dataset.index);
  const previous = S.gc[index];
  if (!previous) return;
  if (button.dataset.action === "delete") {
    S.gc.splice(index, 1);
  } else {
    const name = button.parentElement.querySelector("input").value.trim();
    if (name === previous) return;
    if (!name || S.gc.includes(name) || S.g.some(record => record.c === name && motoGroup(name) !== motoGroup(previous))) {
      return msg("Escribe un nombre nuevo para la categoría");
    }
    S.gKinds = {...S.gKinds, [name]:motoGroup(previous)};
    S.gc[index] = name;
    S.g.forEach(record => { if (record.c === previous) record.c = name; });
  }
  save();
  all();
  msg(button.dataset.action === "delete" ? "Categoría quitada. Se conservó el historial." : "Categoría actualizada");
};

function clearExpenseForm() {
  editingExpense = null;
  updateExpenseWallets("");
  $("gt").disabled = false;
  $("expense-budget-next").checked = false;
  ["gv", "expense-note"].forEach(id => { $(id).value = ""; });
  $("addG").textContent = "Guardar gasto";
  $("cancel-expense").hidden = true;
  refreshExpenseFields();
}

function openExpense(type, record = null) {
  clearExpenseForm();
  $("gt").value = type;
  $("gft").value = type;
  if (record) {
    editingExpense = {type, id:record.id};
    $("gt").disabled = Boolean(record.t || record.m);
    $("gf").value = record.f;
    $("expense-budget-next").checked = Boolean(record.budgetMonth);
    $("gfm").value = record.f.slice(0,7);
    $("gfc").value = "";
    $("gv").value = cop(record.v);
    $("expense-note").value = expenseObservation(record);
    $("addG").textContent = "Guardar cambios";
    $("cancel-expense").hidden = false;
  }
  updateExpenseWallets(record?.wallet || "");
  refreshExpenseFields(record?.c);
  renderHist();
  showTab("gas");
}

function expenseObservation(record) {
  return record.d || record.n || "";
}

function renderHist() {
  const type = $("gft").value;
  const records = expenseRecords(type);
  const month = $("gfm").value || iso(new Date()).slice(0,7);
  renderMonthCaption("expense-month-text", month);
  const monthly = records.filter(record => record.f.slice(0,7) === month);
  const category = $("gfc").value;
  const categories = [...new Set([...expenseCategories(type), ...monthly.map(record => record.c)])].filter(Boolean);
  $("gfc").innerHTML = '<option value="">Todas las categorías</option>' + categories.map(expenseOption).join("");
  if (categories.includes(category)) $("gfc").value = category;
  const filtered = monthly.filter(record => !$("gfc").value || record.c === $("gfc").value)
    .sort((a,b) => b.f.localeCompare(a.f) || b.id - a.id);
  const today = iso(new Date());
  const week = currentWeek();
  const sum = list => list.reduce((total, record) => total + record.v, 0);
  $("gsum").innerHTML =
    row("Hoy", cop(sum(records.filter(record => record.f === today)))) +
    row("Semana " + week.number, cop(sum(records.filter(record => record.f >= week.start && record.f <= week.end)))) +
    row("Total del filtro", cop(sum(filtered)));
  $("hist").innerHTML = filtered.length ? filtered.map(record => {
    const detail = [esc(walletAccounts().find(a=>walletKey(a.name)===record.wallet)?.name || ""), esc(expenseObservation(record))].filter(Boolean).join(" · ");
    return '<div class="item expense-record"><time class="mute expense-date" datetime="' + esc(record.f) + '">' + esc(dmy(record.f)) + '</time><div class="expense-detail"><div>' + esc(record.c || "Sin categoría") + ' · ' + cop(record.v) +
      '</div>' + (detail ? '<div class="mute">' + detail + '</div>' : '') + '</div><span class="expense-actions"><button class="x" data-a="e" data-id="' + record.id +
      '">Editar</button><button class="x" data-a="d" data-id="' + record.id + '">Borrar</button></span></div>';
  }).join("") : '<p class="mute">Sin gastos para este filtro.</p>';
}

$("addG").onclick = function() {
  const type = $("gt").value;
  const category = $("gc").value;
  const value = money($("gv").value);
  if (!category) return msg("Agrega o selecciona una categoría");
  if (!value) return msg("Escribe el valor");
  const day = $("gf").value || iso(new Date());
  const id = editingExpense?.id ?? uid();
  const previous = editingExpense && expenseRecords(editingExpense.type).find(record => record.id === id);
  if (editingExpense && !previous) return msg("El gasto ya no está disponible. Cancela la edición.");
  const record = {id, f:day, c:category, v:value};
  const accountKey=$("expense-wallet").value;
  if (accountKey) {
    if (!walletAccounts().some(account=>walletKey(account.name)===accountKey)) return msg("La cuenta elegida ya no está disponible");
    record.wallet=accountKey;
  }
  const note = $("expense-note").value.trim();
  if (type === "personal") {
    record.n = note;
    if ($("expense-budget-next").checked) record.budgetMonth = nextExpenseBudgetMonth(day);
    $("bm").value = expenseBudgetMonth(record);
  } else {
    record.d = note;
    if (previous?.km != null) record.km = previous.km;
    if (previous?.m || previous?.t) {
      const flag = previous.m ? "m" : "t";
      record[flag] = 1;
      S[flag] = S[flag].map(entry => entry.id === id ? {...entry, f:day, v:value} : entry);
    }
  }
  if (previous) {
    const collection = expenseRecords(editingExpense.type);
    collection.splice(collection.indexOf(previous), 1);
  }
  expenseRecords(type).push(record);
  applyExpenseWalletChange(previous,record);
  $("gft").value = type;
  $("gfm").value = day.slice(0,7);
  $("gfc").value = "";
  clearExpenseForm();
  save();
  all();
  msg(previous ? "Gasto actualizado" : "Gasto guardado");
};

$("hist").onclick = function(event) {
  const button = event.target.closest("button[data-id]");
  if (!button) return;
  const type = $("gft").value;
  const collection = expenseRecords(type);
  const record = collection.find(item => item.id === Number(button.dataset.id));
  if (!record) return;
  if (button.dataset.a === "e") return openExpense(type, record);
  cdel(button, () => {
    const index = collection.indexOf(record);
    if (index < 0) return;
    collection.splice(index,1);
    applyExpenseWalletChange(record);
    if (record.t) S.t = S.t.filter(entry => entry.id !== record.id);
    if (record.m) S.m = S.m.filter(entry => entry.id !== record.id);
    if (editingExpense?.id === record.id && editingExpense.type === type) clearExpenseForm();
    save();
    all();
    msg("Gasto borrado");
  });
};

$("personal-expense").onclick = () => openExpense("personal");
$("bhist").onclick = function(event) {
  const button = event.target.closest("button[data-id]");
  const record = button && S.b.e.find(item => item.id === Number(button.dataset.id));
  if (record) openExpense("personal", record);
};
$("edit-categories").onclick = function() {
  const personal = $("gt").value === "personal";
  showTab(personal ? "bud" : "set");
  if (!personal) $("moto-categories").open = true;
  $(personal ? "personal-categories" : "moto-categories").scrollIntoView({block:"start"});
};
$("cancel-expense").onclick = clearExpenseForm;
$("gt").onchange = function() {
  refreshExpenseFields();
  $("gft").value = $("gt").value;
  renderHist();
};

$("gf").value = iso(new Date());
$("gfm").value = $("gf").value.slice(0,7);
$("gft").onchange = $("gfm").onchange = $("gfc").onchange = renderHist;
