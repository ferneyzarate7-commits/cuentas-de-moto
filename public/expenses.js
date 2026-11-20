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

function refreshExpenseFields(preferred = $("gc").value) {
  const type = $("gt").value;
  const categories = [...expenseCategories(type)];
  if (editingExpense?.type === type) {
    const previous = expenseRecords(type).find(record => record.id === editingExpense.id)?.c;
    if (previous && !categories.includes(previous)) categories.push(previous);
  }
  $("gc").innerHTML = categories.map(expenseOption).join("");
  if (categories.includes(preferred)) $("gc").value = preferred;
  updateExpenseDetails();
}

function updateExpenseDetails() {
  const isMoto = $("gt").value === "moto";
  $("expense-km").hidden = !isMoto;
  $("gallons-field").hidden = !isMoto || motoGroup($("gc").value) !== "fuel";
  $("gnote").hidden = !isMoto;
  $("gnote").textContent = "Gasolina y mant. pueden descontarse según lo registrado o calcularse por km. Cambia ese criterio en Ajustes.";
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
  $("gt").disabled = false;
  ["gv", "gk", "gg"].forEach(id => { $(id).value = ""; });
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
    $("gfm").value = record.f.slice(0,7);
    $("gfc").value = "";
    $("gv").value = cop(record.v);
    const tank = record.t ? S.t.find(entry => entry.id === record.id) : null;
    $("gk").value = record.km || tank?.km || "";
    $("gg").value = tank?.gal || "";
    $("addG").textContent = "Guardar cambios";
    $("cancel-expense").hidden = false;
  }
  refreshExpenseFields(record?.c);
  renderHist();
  showTab("gas");
}

function renderHist() {
  const type = $("gft").value;
  const records = expenseRecords(type);
  const month = $("gfm").value || iso(new Date()).slice(0,7);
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
    const tank = record.t ? S.t.find(entry => entry.id === record.id) : null;
    const km = record.km || tank?.km;
    const detail = [dmy(record.f), esc(record.d || record.n || ""), km ? km + " km" : "", tank?.gal ? tank.gal + " gal" : ""]
      .filter(Boolean).join(" · ");
    return '<div class="item"><div><div>' + esc(record.c || "Sin categoría") + ' · ' + cop(record.v) +
      '</div><div class="mute">' + detail + '</div></div><span class="expense-actions"><button class="x" data-a="e" data-id="' + record.id +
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
  if (type === "personal") {
    if (previous?.n || previous?.d) record.n = previous.n || previous.d;
    $("bm").value = day.slice(0,7);
  } else {
    if (previous?.d || previous?.n) record.d = previous.d || previous.n;
    record.km = num($("gk").value) || null;
    const gallons = $("gallons-field").hidden ? 0 : num($("gg").value);
    if (previous?.m) {
      record.m = 1;
      S.m = S.m.map(entry => entry.id === id ? {...entry, f:day, v:value, km:record.km || entry.km} : entry);
    }
    if (gallons > 0) {
      record.t = 1;
      S.t = S.t.filter(entry => entry.id !== id);
      S.t.push({id, f:day, km:record.km || 0, gal:gallons, v:value});
    } else if (previous?.t) {
      S.t = S.t.filter(entry => entry.id !== id);
    }
    if (record.km) bump(record.km);
  }
  if (previous) {
    const collection = expenseRecords(editingExpense.type);
    collection.splice(collection.indexOf(previous), 1);
  }
  expenseRecords(type).push(record);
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
  $(personal ? "personal-categories" : "moto-categories").scrollIntoView({block:"start"});
};
$("cancel-expense").onclick = clearExpenseForm;
$("gt").onchange = function() {
  refreshExpenseFields();
  $("gft").value = $("gt").value;
  renderHist();
};
$("gc").onchange = updateExpenseDetails;
$("gf").value = iso(new Date());
$("gfm").value = $("gf").value.slice(0,7);
$("gft").onchange = $("gfm").onchange = $("gfc").onchange = renderHist;
