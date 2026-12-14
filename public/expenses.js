let editingExpense = null;
let expenseDraftBaseline = null;
let expenseDateFollowsToday = true;
let pendingExpenseReplacement = null;
let expenseSyncConflict = null;

function expenseFormSnapshot() {
  const amount = $("gv").value;
  // Formatting a valid amount (e.g. 25000 -> $25.000) is not an edit.
  return JSON.stringify([
    $("gt").value, $("gf").value, $("gc").value, $("expense-wallet").value,
    parseExpenseAmount(amount) ?? amount, $("expense-note").value,
    $("gt").value === "personal" && $("expense-budget-next").checked
  ]);
}

function expenseFormHasDraft() {
  return expenseDraftBaseline !== null && expenseFormSnapshot() !== expenseDraftBaseline;
}

function markExpenseFormClean() {
  expenseDraftBaseline = expenseFormSnapshot();
}

const expenseDraftPrompt = document.createElement("div");
expenseDraftPrompt.id = "expense-draft-prompt";
expenseDraftPrompt.className = "expense-draft-prompt";
expenseDraftPrompt.hidden = true;
expenseDraftPrompt.setAttribute("role", "group");
expenseDraftPrompt.setAttribute("aria-labelledby", "expense-draft-heading");
expenseDraftPrompt.setAttribute("aria-describedby", "expense-draft-message");
expenseDraftPrompt.innerHTML =
  '<strong id="expense-draft-heading">Tienes un gasto sin guardar</strong>' +
  '<p id="expense-draft-message" aria-live="polite"></p>' +
  '<div class="expense-draft-actions"><button type="button" class="sec" id="expense-draft-keep">Seguir editando</button>' +
  '<button type="button" class="sec" id="expense-draft-discard">Descartar gasto</button></div>';
$("gv").closest(".expense-value-source").before(expenseDraftPrompt);

function closeExpenseDraftPrompt() {
  pendingExpenseReplacement = null;
  expenseDraftPrompt.hidden = true;
}

function showExpenseForm() {
  showTab("gas");
  window.MotoTabs?.select("gas", "register");
}

function expenseDictationDraft() {
  return $("dictation-panel").hidden?"":$("expense-dictation").value.trim();
}
function replaceExpenseDraft(action, message = "Si abres otro gasto, perderás este borrador.", {keepDictation=false}={}) {
  if (expenseFormHasDraft() || (!keepDictation && expenseDictationDraft())) {
    pendingExpenseReplacement = action;
    $("expense-draft-message").textContent = message;
    showExpenseForm();
    expenseDraftPrompt.hidden = false;
    $("expense-draft-keep").focus();
    return false;
  }
  closeExpenseDraftPrompt();
  action();
  return true;
}

$("expense-draft-keep").onclick = () => {
  closeExpenseDraftPrompt();
  const form = $("expense-register");
  const active = form.querySelector("[aria-invalid=true]") || $("gv");
  active.focus();
};
$("expense-draft-discard").onclick = () => {
  const action = pendingExpenseReplacement;
  closeExpenseDraftPrompt();
  action?.();
  window.MotoFormDrafts?.capture("expense",{clearIfClean:true});
  if (document.activeElement === document.body) $("gv").focus();
};

// Compare the source the form was opened against, not just the newest local
// collection: a standalone Safari resume can replace S while this form is open.
const expenseFormFieldIds=["gt","gf","gc","expense-wallet","gv","expense-note","expense-budget-next"];
function expenseFormFields(){
  return Object.fromEntries(expenseFormFieldIds.map(id=>[id,id==="expense-budget-next"?$(id).checked:$(id).value]));
}
function expenseFieldValue(id,value){
  return id==="gv" ? (parseExpenseAmount(value) ?? value) : value;
}
function expenseEditSource(type,record){
  if(!record) return null;
  const ordered = value=>value && typeof value==="object"
    ? Object.fromEntries(Object.keys(value).sort().map(key=>[key,value[key]])) : value;
  const flag=type==="moto" && (record.m?"m":record.t?"t":"");
  return JSON.stringify([ordered(record),flag?ordered(S[flag].find(item=>item.id===record.id)):""]);
}
const expenseSyncPanel=document.createElement("div");
expenseSyncPanel.id="expense-sync-conflict";
expenseSyncPanel.className="expense-draft-prompt";
expenseSyncPanel.hidden=true;
expenseSyncPanel.setAttribute("role","group");
expenseSyncPanel.setAttribute("aria-labelledby","expense-sync-title");
expenseSyncPanel.setAttribute("aria-describedby","expense-sync-detail");
expenseSyncPanel.innerHTML='<strong id="expense-sync-title">El gasto cambió en otro dispositivo</strong>'+
  '<p id="expense-sync-detail" role="status"></p>'+
  '<div class="expense-draft-actions"><button type="button" class="sec" id="expense-sync-load"></button>'+
  '<button type="button" class="sec" id="expense-sync-review"></button></div>';
expenseDraftPrompt.before(expenseSyncPanel);
function clearExpenseConflict(){
  expenseSyncConflict=null;
  expenseSyncPanel.hidden=true;
}
function matchingExpense(type,id){
  const expected=expenseRecords(type).find(item=>item.id===id);
  if(expected) return {type,record:expected};
  const other=type==="moto"?"personal":"moto";
  const moved=expenseRecords(other).find(item=>item.id===id);
  return {type:moved?other:type,record:moved||null};
}
function captureExpenseRefresh(){
  if (!editingExpense && !expenseFormHasDraft()) return null;
  return {edit:editingExpense, fields:expenseFormFields(),edited:expenseFormHasDraft()};
}
function restoreExpenseChoices(fields){
  // Keep the entered date first; it controls which category choices are available.
  $("gt").value=fields.gt;
  $("gf").value=fields.gf;
  $("expense-budget-next").checked=fields["expense-budget-next"];
  refreshExpenseFields(fields.gc);
  const category=$("gc");
  if(fields.gc && category.value!==fields.gc){
    const unavailable=new Option(fields.gc+" · no disponible",fields.gc);
    unavailable.dataset.unavailable="true";
    category.add(unavailable);
    category.value=fields.gc;
  }
  updateExpenseWallets(fields["expense-wallet"]);
  const account=$("expense-wallet");
  if(fields["expense-wallet"] && account.value!==fields["expense-wallet"]){
    account.add(new Option(fields["expense-wallet"]+" · no disponible",fields["expense-wallet"]));
    account.value=fields["expense-wallet"];
  }
  $("gv").value=fields.gv;
  $("expense-note").value=fields["expense-note"];
  setExpenseAmountError(fields.gv.trim() && parseExpenseAmount(fields.gv)===null ? invalidExpenseAmount : "");
  showCategoryBalance();
  updateExpensePaymentFields();
}
function showExpenseConflict(type,record){
  expenseSyncConflict={type,record};
  $("expense-sync-title").textContent=record?"El gasto cambió en otro dispositivo":"El gasto se borró en otro dispositivo";
  const summary=record?cop(record.v)+" · "+record.c+" · "+dmy(record.f) : "";
  $("expense-sync-detail").textContent=record
    ?"Versión sincronizada: "+summary+". Tu borrador sigue aquí. Conserva los campos que editaste y actualiza los demás, o carga la versión sincronizada completa."
    :"Tu borrador sigue aquí. Descártalo o prepáralo como gasto nuevo; no se guardará ni se descontará nada hasta que lo confirmes.";
  $("expense-sync-load").textContent=record?"Cargar versión sincronizada":"Descartar borrador";
  $("expense-sync-review").textContent=record?"Revisar mis cambios":"Preparar un gasto nuevo";
  expenseSyncPanel.hidden=false;
}
function refreshOpenExpense(snapshot){
  if(!snapshot || editingExpense!==snapshot.edit) return;
  if(!snapshot.edit){
    restoreExpenseChoices(snapshot.fields);
    return;
  }
  const {type,record}=matchingExpense(snapshot.edit.type,snapshot.edit.id);
  const changed=type!==snapshot.edit.type || expenseEditSource(type,record)!==snapshot.edit.signature;
  if(changed && !snapshot.edited && !expenseSyncConflict){
    showExpenseRecord(type,record,{reveal:false});
    return;
  }
  if(snapshot.edited || expenseSyncConflict) restoreExpenseChoices(snapshot.fields);
  if(changed) showExpenseConflict(type,record);
  else if(expenseSyncConflict) clearExpenseConflict();
}
function checkEditedExpenseSource(){
  if(!editingExpense) return true;
  const {type,record}=matchingExpense(editingExpense.type,editingExpense.id);
  if(type===editingExpense.type && expenseEditSource(type,record)===editingExpense.signature) return true;
  showExpenseConflict(type,record);
  expenseSyncPanel.scrollIntoView({block:"nearest"});
  $("expense-sync-review").focus({preventScroll:true});
  return false;
}
$("expense-sync-load").onclick=()=>{
  if (!editingExpense || !expenseSyncConflict) return;
  const {type,record}=matchingExpense(editingExpense.type,editingExpense.id);
  showExpenseRecord(type,record);
  window.MotoFormDrafts?.clear("expense");
  $("gv").focus({preventScroll:true});
};
$("expense-sync-review").onclick=()=>{
  if (!editingExpense || !expenseSyncConflict) return;
  const draft=expenseFormFields(), original=editingExpense.fields;
  const {type,record}=matchingExpense(editingExpense.type,editingExpense.id);
  showExpenseRecord(type,record);
  if(record){
    const merged=expenseFormFields();
    for(const id of expenseFormFieldIds){
      if ((id==="gt" && $("gt").disabled) || (id==="gv" && $("gv").readOnly) ||
          ((id==="expense-wallet" || id==="expense-budget-next") && $(id).disabled)) continue;
      if(expenseFieldValue(id,draft[id])!==expenseFieldValue(id,original[id])) merged[id]=draft[id];
    }
    restoreExpenseChoices(merged);
    msg("Revisa el gasto combinado antes de guardar.");
  }else{
    restoreExpenseChoices(draft);
    msg("Borrador preparado. Verifica los datos antes de guardar como otro gasto.");
  }
  window.MotoFormDrafts?.capture("expense",{clearIfClean:true});
  $("gv").focus({preventScroll:true});
};
function refreshExpenseDateForToday(day){
  const field=$("gf");
  // A draft includes a budget assignment and any dictation not yet applied.
  if(!expenseDateFollowsToday || editingExpense || expenseDraftBaseline===null ||
    field.value===day || !validISODate(field.value) || expenseFormHasDraft() ||
    (expenseRecognition || (!$("dictation-panel").hidden && $("expense-dictation").value.trim()))) return false;
  field.value=day;
  refreshExpenseFields();
  updateDateWeekday(field);
  markExpenseFormClean();
  return true;
}
function captureLocalExpenseDraft(){
  const text=$("dictation-panel").hidden?"":$("expense-dictation").value;
  if(!expenseFormHasDraft()&&!expenseSyncConflict&&!text.trim())return null;
  return {fields:expenseFormFields(),edit:editingExpense,baseline:expenseDraftBaseline,
    followsToday:expenseDateFollowsToday,dictation:text};
}
function restoreLocalExpenseDraft(draft){
  const types=["moto","personal"];
  const validFields=fields=>fields&&types.includes(fields.gt)&&expenseFormFieldIds.every(id=>
    typeof fields[id]===(id==="expense-budget-next"?"boolean":"string"));
  if(!validFields(draft?.fields)||typeof draft.baseline!=="string")return false;
  const old=draft.edit, isEdit=old&&types.includes(old.type)&&Number.isSafeInteger(old.id)&&
    typeof old.signature==="string"&&validFields(old.fields);
  if(old&&!isEdit)return false;
  const found=isEdit?matchingExpense(old.type,old.id):null;
  if(found?.record)showExpenseRecord(found.type,found.record,{reveal:false});
  else clearExpenseForm(draft.fields.gt);
  const storedBaseline=expenseDraftBaseline;
  if(isEdit){
    editingExpense=old;
    $("addG").textContent="Guardar cambios";
    $("cancel-expense").hidden=false;
  }
  restoreExpenseChoices(draft.fields);
  expenseDateFollowsToday=Boolean(draft.followsToday);
  if(typeof draft.dictation==="string"&&draft.dictation.trim()){
    $("dictation-panel").hidden=false;
    $("expense-dictation").value=draft.dictation;
  }
  if(found?.record&&expenseFormSnapshot()===storedBaseline&&found.type===old.type&&
    expenseEditSource(found.type,found.record)!==old.signature&&!draft.dictation){
    showExpenseRecord(found.type,found.record,{reveal:false});
    return false;
  }
  expenseDraftBaseline=draft.baseline;
  if(isEdit && (found.type!==old.type||expenseEditSource(found.type,found.record)!==old.signature))
    showExpenseConflict(found.type,found.record);
  return true;
}
window.MotoExpenseRefresh={capture:captureExpenseRefresh,restore:refreshOpenExpense,
  refreshDateForToday:refreshExpenseDateForToday,captureLocal:captureLocalExpenseDraft,restoreLocal:restoreLocalExpenseDraft};

function motoGroup(category) {
  if (category === "Moto") return "fuel";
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

function expenseCategories(type,month=null) {
  if(type!=="personal") return S.gc;
  const names=Object.keys(S.b.cat);
  if(!month || typeof budgetCategoryArchived!=="function") return names;
  return names.filter(name=>!budgetCategoryArchived(name,month));
}
function explicitPersonalExpenseMonth(day, previous=getEditedExpense(), next=$("expense-budget-next").checked) {
  if(editingExpense?.type==="personal"){
    if(previous?.scheduledFor && !expenseAwaitingPayment(previous)) return expenseBudgetMonth(previous);
    if(previous?.budgetMonth && day===previous.f && next===(expenseBudgetMonth(previous)!==previous.f.slice(0,7)))
      return previous.budgetMonth;
  }
  return next ? nextExpenseBudgetMonth(day) : undefined;
}
function personalExpenseFormMonth() {
  const day=$("gf").value || motoDay();
  return explicitPersonalExpenseMonth(day) || day.slice(0,7);
}

function expenseOption(category) {
  return '<option value="' + esc(category) + '">' + esc(category) + '</option>';
}

function expenseBudgetMonth(record) {
  return record.budgetMonth || (validISODate(record.scheduledFor)?record.scheduledFor:record.f).slice(0, 7);
}

function nextExpenseBudgetMonth(day) {
  const [year, month] = day.split("-").map(Number);
  return iso(new Date(year, month, 1)).slice(0, 7);
}

function showCategoryBalance() {
  const output=$("category-balance"), day=$("gf").value || motoDay();
  const month=personalExpenseFormMonth(), category=$("gc").value;
  renderMonthCaption("expense-budget-caption",month);
  output.hidden=$("gt").value!=="personal" || !month || !category;
  if(output.hidden) return;
  const today=motoDay();
  const remainingFor=(name,key)=>{
    const plan=categoryPlan(name,key);
    if(!(plan>0)) return null;
    return plan-S.b.e.reduce((sum,item)=>item.c===name && expenseBudgetMonth(item)===key &&
      expenseWasPaid(item,today) ? sum+item.v : sum,0);
  };
  const previous=getEditedExpense();
  const pending=previous ? expenseAwaitingPayment(previous) : day>today;
  const actual=remainingFor(category,month);
  const amount=parseExpenseAmount($("gv").value);
  const originalMonth=editingExpense?.type==="personal" && previous ? expenseBudgetMonth(previous) : "";
  const wasPaid=Boolean(originalMonth && expenseWasPaid(previous,today));
  const sameBucket=wasPaid && previous.c===category && originalMonth===month;
  const oldAvailable=wasPaid && !sameBucket ? remainingFor(previous.c,originalMonth) : null;
  const projected=actual!==null && amount!==null && validISODate(day) && day<=today && !pending &&
    !$("gc").selectedOptions[0]?.dataset.unavailable ? actual+(sameBucket?previous.v:0)-amount : null;
  const monthLabel=key=>new Intl.DateTimeFormat("es-CO",{month:"long",year:"numeric"}).format(new Date(key+"-01T12:00:00"));
  const amountRow=(label,value)=>row(label,cop(value),value<0?"neg":"");
  const originalScope=oldAvailable!==null && projected!==null
    ? '<small class="expense-budget-old-scope">Al guardar, '+esc(previous.c)+' ('+esc(monthLabel(originalMonth))+
      ') quedaría con '+cop(oldAvailable+previous.v)+' disponible.</small>' : "";
  const current=actual===null?"Sin presupuesto mensual":
    actual<0?"Excedido por "+cop(-actual):"Quedan "+cop(actual);
  const content=editingExpense
    ? (actual===null?'<div>'+current+'</div>':
      '<div class="expense-category-preview">'+amountRow("Disponible hoy",actual)+
      (projected!==null?amountRow("Disponible si guardas",projected):"")+'</div>')+
      originalScope+(pending?'<small class="expense-budget-old-scope">Un gasto programado no se descuenta hasta confirmar su pago.</small>':"")
    : current;
  if(output.innerHTML!==content) output.innerHTML=content;
}
$("gc").addEventListener("change", showCategoryBalance);
$("expense-budget-next").addEventListener("change", () => refreshExpenseFields());
function expenseDateChosen(){
  expenseDateFollowsToday=false;
  refreshExpenseFields();
}
$("gf").addEventListener("input",expenseDateChosen);
$("gf").addEventListener("change",expenseDateChosen);

function refreshExpenseFields(preferred = $("gc").value) {
  const type = $("gt").value;
  $("expense-budget-field").hidden = type !== "personal";
  const categories = [...expenseCategories(type,type==="personal"?personalExpenseFormMonth():null)];
  if (editingExpense?.type === type) {
    const previous = expenseRecords(type).find(record => record.id === editingExpense.id)?.c;
    if (previous && (type!=="personal" || personalExpenseFormMonth()===expenseBudgetMonth(getEditedExpense())) && !categories.includes(previous)) categories.push(previous);
  }
  $("gc").innerHTML = categories.map(expenseOption).join("");
  if (categories.includes(preferred)) $("gc").value = preferred;
  else if (preferred) {
    const unavailable=new Option(preferred+" · no disponible",preferred);
    unavailable.dataset.unavailable="true";
    unavailable.disabled=true;
    $("gc").add(unavailable);
    $("gc").value=preferred;
  }
  showCategoryBalance();
  updateExpensePaymentFields();
}

function updateExpenseWallets(selected = $("expense-wallet").value) {
  const field=$("expense-wallet");
  const unchanged=!expenseFormHasDraft() && field.value===selected;
  const accounts=walletAccounts();
  field.replaceChildren(new Option("Sin asignar", ""), ...accounts.map(account=>
    new Option(walletChoiceLabel(account,accounts)+" · "+cop(account.balance),walletKey(account.name))));
  if ([...field.options].some(option=>option.value===selected)) field.value=selected;
  if(unchanged && expenseDraftBaseline!==null) markExpenseFormClean();
}

const linkedDeleteDialog=document.createElement("dialog");
linkedDeleteDialog.id="linked-delete-dialog";
linkedDeleteDialog.setAttribute("aria-labelledby","linked-delete-title");
linkedDeleteDialog.setAttribute("aria-describedby","linked-delete-detail linked-delete-note");
linkedDeleteDialog.innerHTML='<h2 id="linked-delete-title">Gasto y registro vinculados</h2>'+
  '<p id="linked-delete-detail"></p><p id="linked-delete-note" class="mute"></p>'+
  '<p id="linked-delete-error" class="audit2-field-error" role="status" hidden></p>'+
  '<div class="linked-delete-actions"><button type="button" id="linked-delete-only" class="sec"></button>'+
  '<button type="button" id="linked-delete-both" class="sec linked-delete-danger"></button>'+
  '<button type="button" id="linked-delete-cancel" class="sec" autofocus>Cancelar</button></div>';
document.body.append(linkedDeleteDialog);
let pendingLinkedDeletion;

const expenseMarkKeys=["paidOutside","occurrenceMarks"];
function expensePaymentMarks(expenseId){
  return expenseMarkKeys.flatMap(key=>(S.b[key]||[]).filter(mark=>mark.kind!=="vehicle"&&mark.expenseId===expenseId).map(mark=>[key,mark]));
}

function commitRegisterDeletion({type="moto", expenseId, eventId, flag, detachFlag, paymentDisposition}) {
  const backup={g:S.g, b:S.b, m:S.m, t:S.t, wallets:S.wallets};
  const expense=expenseId==null?null:expenseRecords(type).find(record=>record.id===expenseId);
  if(expenseId!=null && !expense) return "El gasto ya no está disponible.";
  const paymentMarks=expense && type==="personal" ? expensePaymentMarks(expenseId) : [];
  if(paymentMarks.length && paymentDisposition!=="keep" && paymentDisposition!=="remove")
    return "El gasto está vinculado a un pago. Elige si quieres conservar o quitar la marca.";
  const wallets=expenseWalletDebited(expense)?walletAccounts().map(account=>walletKey(account.name)===expense.wallet
    ?{...account,balance:account.balance+expense.v}:account):S.wallets;
  if(wallets?.some(account=>!Number.isSafeInteger(account.balance))) return "Revisa el saldo de la cuenta de pago.";
  if(expense) {
    if(type==="personal"){
      const next={...S.b,e:S.b.e.filter(record=>record!==expense)};
      for(const key of expenseMarkKeys){
        const linked=paymentMarks.filter(([source])=>source===key).map(([,mark])=>mark);
        if(!linked.length)continue;
        next[key]=S.b[key].flatMap(mark=>{
          if(!linked.includes(mark))return [mark];
          if(paymentDisposition==="remove")return [];
          const {expenseId:removedId,...independent}=mark;
          const history=recordedPaymentExpense(mark,backup.b.e);
          return [{...independent,expenseDetached:true,
            amount:history?.v ?? independent.amount ?? expense.v,
            paidAt:history?.f ?? independent.paidAt ?? expense.f}];
        });
      }
      S.b=next;
    }else S.g=S.g.filter(record=>record!==expense);
  }
  if(eventId!=null && flag) S[flag]=S[flag].filter(record=>record.id!==eventId);
  if(detachFlag && flag){
    // Preserve the remaining history but remove its link to the item we deleted.
    if(expense && flag==="m" && !S.g.some(record=>record.id===expense.id && record.m)){
      S.m=S.m.map(record=>record.id===expense.id?{...record,g:0}:record);
    }else if(eventId!=null){
      S.g=S.g.map(record=>{
        if(record.id!==eventId || !record[flag]) return record;
        const unlinked={...record};
        delete unlinked[flag];
        return unlinked;
      });
    }
  }
  S.wallets=wallets;
  if(!save({requireLocal:true})){
    S.g=backup.g; S.b=backup.b; S.m=backup.m; S.t=backup.t; S.wallets=backup.wallets;
    return "No se pudo guardar el cambio. Nada se borró. Intenta de nuevo.";
  }
  if(expense && editingExpense?.id===expenseId && editingExpense.type===type){
    clearExpenseForm(type);
    window.MotoFormDrafts?.clear("expense");
  }
  all();
  return "";
}

function openLinkedDeletion(expense, flag, linked, origin, opener) {
  const label=flag==="m"?"mantenimiento":"tanqueada";
  const account=walletAccounts().find(account=>walletKey(account.name)===expense.wallet);
  pendingLinkedDeletion={id:expense.id, flag, origin, opener, label, signature:JSON.stringify([expense,linked])};
  $("linked-delete-title").textContent=flag==="m"?"Gasto vinculado a un mantenimiento":"Gasto vinculado a una tanqueada";
  $("linked-delete-detail").textContent=[linked.c || expense.d || expense.c, dmy(expense.f), cop(expense.v)].filter(Boolean).join(" · ");
  const counterpart=origin==="expense"?"se conserva el "+(flag==="m"?"mantenimiento":"registro de la tanqueada"):"se conserva el gasto";
  const walletNote=account && expenseWalletDebited(expense)?" Si borras el gasto, "+cop(expense.v)+" vuelven al saldo de "+account.name+".":"";
  $("linked-delete-note").textContent="Si borras solo un registro, "+counterpart+"."+walletNote;
  $("linked-delete-only").textContent=origin==="expense"?"Borrar solo el gasto":"Borrar solo "+(flag==="m"?"el mantenimiento":"la tanqueada");
  $("linked-delete-both").textContent="Borrar gasto y "+label;
  $("linked-delete-error").hidden=true;
  linkedDeleteDialog.showModal();
  $("linked-delete-cancel").focus();
}

function openExpenseMarkDeletion(expense, marks, opener){
  const account=walletAccounts().find(account=>walletKey(account.name)===expense.wallet);
  pendingLinkedDeletion={id:expense.id,flag:"payment",opener,signature:JSON.stringify([expense,marks])};
  $("linked-delete-title").textContent="Gasto vinculado a un pago";
  $("linked-delete-detail").textContent=[expense.c,dmy(expense.f),cop(expense.v)].join(" · ");
  $("linked-delete-note").textContent="El gasto se borrará en ambos casos. Si conservas la marca, el pago seguirá como pagado. Si la quitas, volverá a pendientes si no hay otro gasto que lo cubra."+
    (account&&expenseWalletDebited(expense)?" "+cop(expense.v)+" vuelven al saldo de "+account.name+".":"");
  $("linked-delete-only").textContent="Borrar gasto y conservar marca";
  $("linked-delete-both").textContent="Borrar gasto y quitar marca";
  $("linked-delete-error").hidden=true;
  linkedDeleteDialog.showModal();
  $("linked-delete-cancel").focus();
}
function confirmExpenseMarkDeletion(request,remove){
  const error=$("linked-delete-error");
  const fail=message=>{error.textContent=message;error.hidden=false;};
  const expense=S.b.e.find(record=>record.id===request.id);
  const marks=expensePaymentMarks(request.id);
  if(!expense || !marks.length || JSON.stringify([expense,marks])!==request.signature)
    return fail("El gasto o la marca cambiaron. Cancela y vuelve a abrir la confirmación.");
  if(editingExpense?.id===expense.id && editingExpense.type==="personal" && expenseFormHasDraft())
    return fail("Primero guarda o cancela la edición pendiente de este gasto.");
  const failure=commitRegisterDeletion({type:"personal",expenseId:expense.id,paymentDisposition:remove?"remove":"keep"});
  if(failure)return fail(failure);
  linkedDeleteDialog.close();
  if(!request.opener?.isConnected)
    ($("hist").querySelector("summary")||$("t-gas").querySelector("[data-work-switch=history]"))?.focus({preventScroll:true});
  msg(remove?"Gasto borrado y marca retirada":"Gasto borrado; se conservó la marca de pago");
}
function confirmLinkedDeletion(both) {
  const request=pendingLinkedDeletion;
  if(!request) return;
  if(request.flag==="payment")return confirmExpenseMarkDeletion(request,both);
  const {id,flag,origin,label}=request;
  const expense=S.g.find(record=>record.id===id && record[flag]);
  const entry=S[flag].find(record=>record.id===id);
  const showError=message=>{
    const error=$("linked-delete-error");
    error.textContent=message;
    error.hidden=false;
  };
  if(!expense || !entry || JSON.stringify([expense,entry])!==request.signature){
    showError("Los registros cambiaron. Cancela y vuelve a abrir la confirmación.");
    return;
  }
  const removesExpense=both || origin==="expense";
  if(removesExpense && editingExpense?.id===id && editingExpense.type==="moto" && expenseFormHasDraft()){
    showError("Primero guarda o cancela la edición pendiente de este gasto.");
    return;
  }
  const error=commitRegisterDeletion({expenseId:removesExpense?id:null,
    eventId:both || origin==="record"?id:null,flag,detachFlag:!both});
  if(error){showError(error);return;}
  linkedDeleteDialog.close();
  if(!request.opener.isConnected){
    const visibleTarget=origin==="expense"
      ?$("hist").querySelector("summary") || $("t-gas").querySelector("[data-work-switch=history]")
      :$("mhist").querySelector("button") || $("mhist").closest("details")?.querySelector("summary");
    visibleTarget?.focus({preventScroll:true});
  }
  msg(both?"Gasto y "+label+" eliminados":removesExpense?"Gasto borrado; se conservó el registro":"Registro borrado; se conservó el gasto");
}
$("linked-delete-only").onclick=()=>confirmLinkedDeletion(false);
$("linked-delete-both").onclick=()=>confirmLinkedDeletion(true);
$("linked-delete-cancel").onclick=()=>linkedDeleteDialog.close();
linkedDeleteDialog.addEventListener("close",()=>{
  if(linkedDeleteDialog.open) return;
  const opener=pendingLinkedDeletion?.opener;
  pendingLinkedDeletion=null;
  if(opener?.isConnected && opener.getClientRects().length) opener.focus({preventScroll:true});
});

function renderGC() {
  const pristine = !expenseFormHasDraft();
  refreshExpenseFields();
  if (pristine) markExpenseFormClean();
  $("gcl").innerHTML = S.gc.map((name, index) =>
    '<div class="brow category-row"><input value="' + esc(name) + '" aria-label="Categoría ' + esc(name) + '">' +
    '<button class="x" data-index="' + index + '" data-action="save">Guardar</button>' +
    '<button class="x" data-index="' + index + '" data-action="delete">Quitar</button></div>'
  ).join("");
}

$("gca").onclick = function() {
  const name = $("gcn").value.trim();
  if (!name || S.gc.some(existing=>sameRecordLabel(existing,name))) return msg("Escribe un nombre de categoría nuevo");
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
    if (!name || S.gc.some((existing,i)=>i!==index&&sameRecordLabel(existing,name)) || S.g.some(record => record.c === name && motoGroup(name) !== motoGroup(previous))) {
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

function latestExpenseFor(type) {
  return expenseRecords(type).slice().sort((a,b)=>b.f.localeCompare(a.f)||Number(b.id)-Number(a.id))[0]||null;
}
function clearExpenseForm(type=$("gt").value) {
  closeExpenseDraftPrompt();
  clearExpenseConflict();
  if(expenseRecognition){
    const recognition=expenseRecognition;
    expenseRecognition=undefined;
    recognition.onresult=null;recognition.onerror=null;recognition.onend=null;
    try{recognition.abort();}catch{}
    $("dictate-expense").textContent="🎙️ Dictar gasto";
  }
  $("dictation-panel").hidden=true;
  $("expense-dictation").value="";
  $("dictation-result").textContent="";
  editingExpense = null;
  expenseDateFollowsToday = true;
  $("gt").value = type;
  $("gft").value = type;
  $("gf").value = motoDay();
  $("gt").disabled = false;
  $("expense-budget-next").checked = false;
  ["gv", "expense-note"].forEach(id => { $(id).value = ""; });
  setExpenseAmountError("");
  setExpenseStorageError(false);
  $("addG").textContent = "Guardar gasto";
  $("cancel-expense").hidden = true;
  const recent=latestExpenseFor(type);
  refreshExpenseFields(recent?.c||"");
  updateExpenseWallets(recent?.wallet||"");
  markExpenseFormClean();
}

function openExpense(type, record = null) {
  if (record && editingExpense?.type === type && editingExpense.id === record.id && expenseFormHasDraft()) {
    closeExpenseDraftPrompt();
    showExpenseForm();
    return true;
  }
  const id = record?.id;
  return replaceExpenseDraft(() => {
    const current = record ? expenseRecords(type).find(item => item.id === id) : null;
    if (record && !current) return msg("El gasto ya no está disponible.");
    showExpenseRecord(type, current);
  });
}

function showExpenseRecord(type, record, {reveal=true}={}) {
  const historyFields=reveal?{}:Object.fromEntries(["gft","gfm","gfc"].map(id=>[id,$(id).value]));
  clearExpenseForm(type);
  $("gt").value = type;
  $("gft").value = type;
  if (record) {
    editingExpense = {type,id:record.id,signature:expenseEditSource(type,record)};
    $("gt").disabled = Boolean(record.t || record.m);
    $("gf").value = record.f;
    $("expense-budget-next").checked = expenseBudgetMonth(record)!==(record.scheduledFor||record.f).slice(0,7);
    $("gfm").value = expenseHistoryMonth(record,type);
    $("gfc").value = "";
    $("gv").value = cop(record.v);
    $("expense-note").value = expenseObservation(record);
    $("addG").textContent = "Guardar cambios";
    $("cancel-expense").hidden = false;
  }
  updateExpenseWallets(record ? (record.wallet||"") : $("expense-wallet").value);
  refreshExpenseFields(record?.c);
  markExpenseFormClean();
  if(editingExpense) editingExpense.fields=expenseFormFields();
  if(reveal){
    renderHist();
    showExpenseForm();
  }else{
    for(const [id,value] of Object.entries(historyFields)) $(id).value=value;
  }
}

function reservationCategory(group) {
  if(group==="fuel")return S.gc.find(name=>name==="Gasolina"&&motoGroup(name)==="fuel") ||
    S.gc.find(name=>motoGroup(name)==="fuel");
  if(group==="maintenance")return S.gc.find(name=>name===maintenanceExpenseCategory()&&motoGroup(name)==="maintenance");
}
function openReservationExpense(group) {
  return replaceExpenseDraft(()=>{
    const category=reservationCategory(group);
    if(!category)return msg("La categoría elegida ya no está disponible en los gastos de moto.");
    clearExpenseForm("moto");
    refreshExpenseFields(category);
    updateExpenseWallets("");
    markExpenseFormClean();
    renderHist();
    showExpenseForm();
  });
}

function openRunningCostExpense(amount) {
  const date=motoDay();
  const existing=RunningCosts.findTodayExpense(S.g,date);
  if(existing) {
    return openExpense("moto",existing);
  }
  return replaceExpenseDraft(() => presetRunningCostExpense(amount));
}

function presetRunningCostExpense(amount) {
  const date=motoDay();
  clearExpenseForm("moto");
  const preferredCategory=S.gc.includes("Gasolina")?"Gasolina":(S.gc[0]||"");
  refreshExpenseFields(preferredCategory);
  $("gf").value=date;
  $("gv").value=cop(RunningCosts.roundExpenseUp(amount));
  $("expense-note").value=RunningCosts.CONCEPT;
  $("gfm").value=date.slice(0,7);
  $("gfc").value="";
  const nequi=walletAccounts().find(account=>account.name.trim().toLocaleLowerCase("es-CO")==="nequi");
  updateExpenseWallets(nequi?walletKey(nequi.name):"");
  window.MotoFormDrafts?.capture("expense");
  renderHist();
  showExpenseForm();
}

function expenseObservation(record) {
  return record.d || record.n || "";
}

const expenseBudgetMonthFormat = new Intl.DateTimeFormat("es-CO", {month:"short", year:"numeric"});
const expenseHistoryPageSize=15;
let expenseHistoryPage=0, expenseHistoryPageKey="", expenseHistoryReveal=null;
const expenseHistoryByBudget = (type=$("gft").value) =>
  type==="personal" && $("expense-month-basis").value==="budget";
const expenseHistoryMonth = (record,type) =>
  expenseHistoryByBudget(type) ? expenseBudgetMonth(record) : record.f.slice(0,7);
function renderHist() {
  const type = $("gft").value;
  const records = expenseRecords(type);
  const month = $("gfm").value || motoDay().slice(0,7);
  renderMonthCaption("expense-month-text", month);
  const byBudget = expenseHistoryByBudget(type);
  $("expense-budget-filter").hidden = type!=="personal";
  $("gfm").setAttribute("aria-label",byBudget?"Mes del presupuesto":"Mes del movimiento");
  const monthly = records.filter(record => expenseHistoryMonth(record,type) === month);
  const category = $("gfc").value;
  const categories = [...new Set([...expenseCategories(type), ...monthly.map(record => record.c)])].filter(Boolean);
  $("gfc").innerHTML = '<option value="">Todas las categorías</option>' + categories.map(expenseOption).join("");
  if (categories.includes(category)) $("gfc").value = category;
  const selectedCategory = $("gfc").value;
  const query = normalizeDictation($("expense-search").value.trim());
  const monthLabel=$("expense-month-text").textContent;
  const caption=[type==="moto"?"Moto":"Personal",monthLabel,
    byBudget?"Presupuesto":"",selectedCategory,query?"Búsqueda activa":""].filter(Boolean);
  $("expense-filters-caption").textContent=caption.join(" · ");

  $("expense-clear-filters").disabled = !(byBudget || query || selectedCategory || month !== motoDay().slice(0,7));
  const filtered = monthly.filter(record =>
    (!selectedCategory || record.c === selectedCategory) &&
    (!query || normalizeDictation(String(expenseObservation(record))).includes(query)))
    .sort((a,b) => b.f.localeCompare(a.f) || b.id - a.id);
  const total = filtered.reduce((sum, record) => expenseWasPaid(record) ? sum + record.v : sum, 0);
  const pending = filtered.reduce((sum,record)=>expenseWasPaid(record)?sum:sum+record.v,0);
  $("gsum").innerHTML = row("Pagado", cop(total))+(pending?row("Por confirmar",cop(pending)):"");
  const accounts=walletAccounts();
  const wallets = new Map(accounts.map(account => [walletKey(account.name), walletChoiceLabel(account,accounts)]));
  const pageKey=JSON.stringify([type,month,byBudget,selectedCategory,query]);
  if(pageKey!==expenseHistoryPageKey){
    expenseHistoryPageKey=pageKey;
    expenseHistoryPage=0;
  }
  if(expenseHistoryReveal!==null){
    const row=filtered.findIndex(record=>record.id===expenseHistoryReveal);
    if(row>=0) expenseHistoryPage=Math.floor(row/expenseHistoryPageSize);
    expenseHistoryReveal=null;
  }
  const lastPage=Math.max(0,Math.ceil(filtered.length/expenseHistoryPageSize)-1);
  expenseHistoryPage=Math.max(0,Math.min(lastPage,expenseHistoryPage));
  const start=expenseHistoryPage*expenseHistoryPageSize;
  const end=Math.min(start+expenseHistoryPageSize,filtered.length);
  const pager = $("expense-budget-pager");
  const count = $("expense-budget-count");
  pager.hidden = lastPage===0;
  const countLabel = !pager.hidden ? "Mostrando "+(start+1)+(end>start+1?"–"+end:"")+" de "+filtered.length : "";
  if(count.textContent!==countLabel) count.textContent=countLabel;
  $("expense-budget-page-prev").disabled = expenseHistoryPage===0;
  $("expense-budget-page-next").disabled = expenseHistoryPage===lastPage;
  const rows = filtered.slice(start,end).map(record => {
    const detail = [wallets.get(record.wallet), expenseObservation(record)]
      .filter(Boolean).map(esc).join(" · ");
    const name = esc(record.c || "Sin categoría");
    const date = esc(dmy(record.f));
    const budgetMonth = type === "personal" ? expenseBudgetMonth(record) : month;
    const assignedBudget = budgetMonth !== record.f.slice(0,7) && /^\d{4}-(0[1-9]|1[0-2])$/.test(budgetMonth)
      ? '<span class="mute expense-table-detail">Presupuesto: ' +
        esc(expenseBudgetMonthFormat.format(new Date(budgetMonth+"-01T12:00:00"))) + '</span>' : '';
    const fullDate=/^\d{4}-\d{2}-\d{2}$/.test(record.f)?record.f.slice(8)+"/"+record.f.slice(5,7)+"/"+record.f.slice(0,4):dmy(record.f);
    const shortDate=fullDate!==dmy(record.f)?fullDate.slice(0,5):tableDate(record.f);
    return '<tr'+(detail?' class="expense-has-detail"':'')+'><td><time datetime="' + esc(record.f) + '" aria-label="' + esc(fullDate) + '" title="' + esc(fullDate) + '">' + esc(shortDate) + '</time></td>' +
      '<td><strong>' + name + '</strong>' +
      assignedBudget + (expenseAwaitingPayment(record)
        ? '<span class="expense-table-detail '+(record.paymentState==="legacy-debit"?"neg":"mute")+'">'+expenseStatus(record)+'</span>'
        : record.scheduledFor ? '<span class="mute expense-table-detail">Programado: '+esc(dmy(record.scheduledFor))+'</span>' : '') +
      '</td><td class="expense-table-amount">' + cop(record.v) + '</td>' +
      '<td class="expense-table-action"><details class="expense-row-menu"><summary aria-label="Acciones para ' + name +
      ' del ' + date + '"><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.6"/>' +
      '<circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/></svg></summary>' +
      '<div class="expense-row-buttons">'+(expenseAwaitingPayment(record)?
        '<button type="button" class="sec" data-a="p" data-id="'+esc(record.id)+'">Marcar pagado</button>':"")+
      '<button type="button" class="sec" data-a="e" data-id="' + esc(record.id) +
      '">Editar gasto</button><button type="button" class="sec" data-a="d" data-id="' + esc(record.id) +
      '">Borrar gasto</button></div></details></td></tr>' +
      (detail?'<tr class="expense-detail-row"><td colspan="4" class="mute">'+detail+'</td></tr>':'');
  }).join("");
  $("hist").innerHTML = rows ? '<table class="expense-movements-table" aria-label="Movimientos de gastos">' +
    '<thead><tr><th scope="col">Fecha</th><th scope="col">Categoría</th><th scope="col">Valor</th>' +
    '<th scope="col" aria-label="Acciones"></th></tr></thead><tbody>' + rows + '</tbody></table>'
    : '<p class="mute" role="status">' + (query ? 'No hay observaciones que coincidan con la búsqueda en este filtro.' :
      'Sin gastos para este filtro.') + '</p>';
}

const expenseAmountInput=$("gv");
const expenseAmountError=document.createElement("p");
expenseAmountError.id="expense-amount-error";
expenseAmountError.className="audit2-field-error";
expenseAmountError.hidden=true;
expenseAmountError.setAttribute("aria-live","polite");
expenseAmountInput.closest(".expense-value-source").after(expenseAmountError);
const expenseStorageError=document.createElement("div");
expenseStorageError.id="expense-storage-error";
expenseStorageError.className="audit2-storage-error";
expenseStorageError.setAttribute("role","status");
expenseStorageError.hidden=true;
expenseStorageError.innerHTML="<strong>No se guardó el gasto</strong><p>Conservamos lo que escribiste. Reintenta antes de cerrar.</p>";
$("addG").before(expenseStorageError);
const expensePaymentHint=document.createElement("p");
expensePaymentHint.id="expense-payment-hint";
expensePaymentHint.className="mute";
expensePaymentHint.hidden=true;
$("gf").setAttribute("aria-describedby",expensePaymentHint.id);
$("gf").closest(".field-pair").after(expensePaymentHint);

function getEditedExpense(){
  return editingExpense && expenseRecords(editingExpense.type).find(record=>record.id===editingExpense.id);
}
function updateExpensePaymentFields(){
  const existing=getEditedExpense(), today=motoDay();
  const future=$("gf").value>today;
  const pending=existing ? expenseAwaitingPayment(existing) : future;
  const legacy=existing?.paymentState==="legacy-debit";
  $("expense-wallet").disabled = legacy;
  $("gv").readOnly = legacy;
  $("expense-budget-next").disabled=Boolean(existing?.scheduledFor && !pending);
  $("gf").max=existing && !pending ? today : "";
  document.querySelector('label[for="gf"]').textContent=pending?"Fecha prevista":"Fecha de pago";
  const service=existing?.m?S.m.find(entry=>entry.id===existing.id):null;
  expensePaymentHint.hidden=!pending && !existing?.scheduledFor && !service;
  expensePaymentHint.textContent=legacy
    ? "El saldo de la cuenta ya se descontó en una versión anterior. Confirma la fecha real desde Movimientos sin volver a descontar."
    : pending ? "Programado. No se descuenta hasta que lo marques pagado en Movimientos."
    : existing?.scheduledFor ? "Fecha prevista anterior: "+dmy(existing.scheduledFor)+"." : "";
  if(service) expensePaymentHint.textContent=[expensePaymentHint.textContent,
    "Fecha del servicio: "+dmy(service.f)+". Se conserva al editar el pago."].filter(Boolean).join(" ");
  $("addG").textContent=!expenseStorageError.hidden?"Reintentar guardado":editingExpense?"Guardar cambios":pending?"Programar gasto":"Guardar gasto";
}
function setExpenseStorageError(failed) {
  expenseStorageError.hidden=!failed;
  updateExpensePaymentFields();
}
function setExpenseAmountError(message) {
  expenseAmountError.textContent=message;
  expenseAmountError.hidden=!message;
  if(message) {
    expenseAmountInput.setAttribute("aria-invalid","true");
    expenseAmountInput.setAttribute("aria-describedby","expense-amount-error");
  } else {
    expenseAmountInput.removeAttribute("aria-invalid");
    expenseAmountInput.removeAttribute("aria-describedby");
  }
}
function parseExpenseAmount(raw) {
  const text=String(raw).trim().replace(/^\$\s*/,"");
  if(!/^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(text)) return null;
  const amount=Number(text.replaceAll(".",""));
  return Number.isSafeInteger(amount) && amount>0 ? amount : null;
}
const invalidExpenseAmount="Usa pesos enteros mayores que cero: escribe 2550 o 2.550.";
expenseAmountInput.addEventListener("input",()=>{
  setExpenseAmountError(expenseAmountInput.value.trim() && parseExpenseAmount(expenseAmountInput.value)===null?invalidExpenseAmount:"");
  showCategoryBalance();
});
$("addG").onclick = function() {
  if(!checkEditedExpenseSource()) return;
  const type = $("gt").value;
  const category = $("gc").value;
  const value = parseExpenseAmount(expenseAmountInput.value);
  const day = $("gf").value;
  if (!validISODate(day)) {$("gf").focus();return msg("Elige una fecha válida para el gasto");}
  if (!category) return msg("Agrega o selecciona una categoría");
  if($("gc").selectedOptions[0]?.dataset.unavailable)
    return msg("La categoría ya no está disponible. Elige otra categoría.");
  if (value===null) {
    setExpenseAmountError(invalidExpenseAmount);
    expenseAmountInput.focus();
    return;
  }
  const today=motoDay();
  const id = editingExpense?.id ?? uid();
  const previous = getEditedExpense();
  if (editingExpense && !previous) return msg("El gasto ya no está disponible. Cancela la edición.");
  const pending=previous ? expenseAwaitingPayment(previous) : day>today;
  if(!pending && day>today) return msg("Un gasto pagado no puede tener una fecha futura.");
  const record = {id, f:day, c:category, v:value, paymentState:pending?
    (previous?.paymentState||"scheduled"):"paid"};
  if(previous?.scheduledFor && !pending) record.scheduledFor=previous.scheduledFor;
  const accountKey=$("expense-wallet").value;
  if (accountKey) {
    if (!walletAccounts().some(account=>walletKey(account.name)===accountKey)) return msg("La cuenta elegida ya no está disponible");
    record.wallet=accountKey;
  }
  if(record.paymentState==="legacy-debit" && (previous.v!==value || previous.wallet!==record.wallet))
    return msg("Confirma primero la fecha real de pago para cambiar la cuenta o el valor.");
  const note = $("expense-note").value.trim();
  let linkedFlag = null;
  if (type === "personal") {
    record.n = note;
    if(previous?.wishId) record.wishId=previous.wishId;
    const assignedMonth=explicitPersonalExpenseMonth(day,previous);
    if(assignedMonth) record.budgetMonth=assignedMonth;
    record.budgetFixed = editingExpense?.type==="personal" && previous?.c===category ?
      paymentWasFixed(previous,category,expenseBudgetMonth(previous)) :
      categorySchedule(category,expenseBudgetMonth(record)).fixed;
  } else {
    record.d = note;
    if (previous?.km != null) record.km = previous.km;
    if (previous?.m || previous?.t) {
      linkedFlag = previous.m ? "m" : "t";
      record[linkedFlag] = 1;
    }
  }
  const duplicate=expenseRecords(type).find(item=>item.id!==id && item.f===record.f &&
    item.c===record.c && item.v===record.v && expenseObservation(item)===note &&
    walletKey(item.wallet||"")===walletKey(record.wallet||""));
  if(duplicate && !window.confirm("Ya existe un gasto igual en esta fecha. ¿Quieres guardar otro de todos modos?")) return;

  // Only commit the entire linked change once all validation and confirmation finish.
  const beforeBalances=walletAccounts();
  const balances=beforeBalances.map(account=>{
    const key=walletKey(account.name);
    return {...account,balance:account.balance+(previous?.wallet===key && expenseWalletDebited(previous) ? previous.v:0)-
      (record.wallet===key && expenseWalletDebited(record) ? record.v:0)};
  });
  if(balances.some(account=>!Number.isSafeInteger(account.balance))) return msg("Revisa el saldo de la cuenta de pago.");
  const insufficient=balances.find((account,i)=>account.balance<0 && account.balance<beforeBalances[i].balance);
  if(insufficient){
    setExpenseAmountError("Saldo insuficiente en "+insufficient.name+". Ajusta el importe o elige otra cuenta.");
    expenseAmountInput.focus();
    return;
  }
  setExpenseAmountError("");
  const moto=S.g.filter(item=>!previous || editingExpense.type!=="moto" || item!==previous);
  const personal=S.b.e.filter(item=>!previous || editingExpense.type!=="personal" || item!==previous);
  (type==="personal"?personal:moto).push(record);
  const linked=linkedFlag ? S[linkedFlag].map(entry=>entry.id===id?{...entry,...(linkedFlag==="t"?{f:day}:{}),v:value}:entry) : null;
  const rollback={g:S.g,e:S.b.e,wallets:S.wallets,linked:linkedFlag?S[linkedFlag]:null};
  S.g=moto; S.b.e=personal; S.wallets=balances;
  if(linkedFlag) S[linkedFlag]=linked;
  if(!save({requireLocal:true})){
    S.g=rollback.g; S.b.e=rollback.e; S.wallets=rollback.wallets;
    if(linkedFlag) S[linkedFlag]=rollback.linked;
    setExpenseStorageError(true);
    return;
  }
  if(type==="personal") $("bm").value=expenseBudgetMonth(record);
  $("gft").value = type;
  $("gfm").value = expenseHistoryMonth(record,type);
  $("gfc").value = "";
  $("expense-search").value = "";
  expenseHistoryPage=0;
  clearExpenseForm(type);
  window.MotoFormDrafts?.clear("expense");
  setExpenseStorageError(false);
  expenseHistoryReveal=record.id;
  all();
  msg(previous ? "Gasto actualizado" : pending ? "Gasto programado" : "Gasto guardado");
};

const expensePaymentDialog=document.createElement("dialog");
expensePaymentDialog.id="expense-payment-dialog";
expensePaymentDialog.className="audit4-expense-payment";
expensePaymentDialog.setAttribute("aria-labelledby","expense-payment-title");
expensePaymentDialog.setAttribute("aria-describedby","expense-payment-detail expense-payment-note");
expensePaymentDialog.innerHTML='<h2 id="expense-payment-title">Confirmar pago</h2>'+
  '<p id="expense-payment-detail"></p><p id="expense-payment-note" class="mute"></p>'+
  '<label for="expense-payment-date">Fecha real del pago</label><input id="expense-payment-date" type="date">'+
  '<p id="expense-payment-error" class="audit2-field-error" role="status" hidden></p>'+
  '<div class="linked-delete-actions"><button type="button" id="expense-payment-confirm">Confirmar pago</button>'+
  '<button type="button" id="expense-payment-cancel" class="sec" autofocus>Cancelar</button></div>';
document.body.append(expensePaymentDialog);
let pendingExpensePayment;

function paymentError(message=""){
  $("expense-payment-error").textContent=message;
  $("expense-payment-error").hidden=!message;
}
function showScheduledExpenseHistory(record,type="personal"){
  $("gft").value=type;
  $("expense-month-basis").value=type==="personal"?"budget":"date";
  $("gfm").value=type==="personal"?expenseBudgetMonth(record):record.f.slice(0,7);
  $("expense-search").value="";
  // Populate categories for the target month before applying the filter.
  $("gfc").value="";
  renderHist();
  $("gfc").value=record.c;
  expenseHistoryPage=0;
  renderHist();
  showTab("gas");
  window.MotoTabs?.select("gas","history");
  const control=$("hist").querySelector('button[data-a="p"][data-id="'+CSS.escape(String(record.id))+'"]');
  const target=(control||$("hist").querySelector('button[data-a="p"]'))?.closest("details")?.querySelector("summary")
    || $("expense-filters").querySelector("summary");
  target?.focus();
  return target;
}
function openExpensePayment(type, record, opener){
  if(!expenseAwaitingPayment(record) || expensePaymentDialog.open) return;
  if(editingExpense?.id===record.id && editingExpense.type===type && expenseFormHasDraft()){
    return msg("Guarda o cancela los cambios de este gasto antes de confirmar su pago.");
  }
  pendingExpensePayment={type,id:record.id,signature:JSON.stringify(record),source:S,opener};
  $("expense-payment-detail").textContent=record.c+" · "+cop(record.v)+" · Previsto: "+dmy(record.f);
  const account=walletAccounts().find(account=>walletKey(account.name)===record.wallet);
  $("expense-payment-note").textContent=record.paymentState==="legacy-debit"
    ? "Este gasto ya se descontó. Confirmar solo registra la fecha real; no vuelve a descontarlo."
    : account ? "Se descontará una sola vez de "+account.name+"." : "Se registrará sin descontar de una cuenta.";
  const date=$("expense-payment-date");
  date.max=date.value=motoDay();
  paymentError();
  expensePaymentDialog.showModal();
  $("expense-payment-cancel").focus();
}
$("expense-payment-date").oninput=()=>paymentError();
$("expense-payment-cancel").onclick=()=>expensePaymentDialog.close();
$("expense-payment-confirm").onclick=()=>{
  const request=pendingExpensePayment;
  if(!request || !expensePaymentDialog.open) return;
  const {type,id,signature}=request;
  const record=expenseRecords(type).find(item=>item.id===id);
  if(request.source!==S || !record || !expenseAwaitingPayment(record) || JSON.stringify(record)!==signature)
    return paymentError("El gasto cambió. Cancela y vuelve a abrirlo.");
  const day=$("expense-payment-date").value;
  if(!validISODate(day) || day>motoDay()){
    $("expense-payment-date").focus();
    return paymentError("Escoge la fecha real del pago: no puede ser futura.");
  }
  if(record.wallet && !walletAccounts().some(account=>walletKey(account.name)===record.wallet))
    return paymentError("La cuenta no está disponible. Revisa el origen del gasto.");
  const paid={...record,f:day,scheduledFor:record.f,paymentState:"paid"};
  const key=record.wallet;
  const backup={moto:S.g,personal:S.b.e,wallets:S.wallets,m:S.m,t:S.t};
  const staged=expenseRecords(type).map(item=>item===record?paid:item);
  const accounts=record.paymentState==="legacy-debit" || !key ? S.wallets : walletAccounts().map(account=>
    walletKey(account.name)===key ? {...account,balance:account.balance-record.v} : account);
  if(accounts?.some(account=>!Number.isSafeInteger(account.balance))) return paymentError("Revisa el saldo de la cuenta.");
  const insufficient=record.paymentState!=="legacy-debit" && key && accounts?.find(account=>
    walletKey(account.name)===key && account.balance<0);
  if(insufficient) return paymentError("Saldo insuficiente en "+insufficient.name+". Cancela y revisa el importe o la cuenta en Movimientos.");
  if(type==="personal") S.b.e=staged; else S.g=staged;
  const flag=type==="moto" && (record.m?"m":record.t?"t":"");
  if(flag==="t") S.t=S.t.map(entry=>entry.id===id?{...entry,f:day}:entry);
  S.wallets=accounts;
  if(!save({requireLocal:true})){
    S.g=backup.moto; S.b.e=backup.personal; S.wallets=backup.wallets; S.m=backup.m; S.t=backup.t;
    return paymentError("No se pudo guardar el pago. No se descontó dinero. Intenta de nuevo.");
  }
  expensePaymentDialog.close();
  if(editingExpense?.id===id && editingExpense.type===type) clearExpenseForm(type);
  $("gfm").value=expenseHistoryMonth(paid,type);
  all();
  const rowAction=$("hist").querySelector('button[data-a="e"][data-id="'+CSS.escape(String(id))+'"]');
  (rowAction?.closest("details")?.querySelector("summary") || $("gfm")).focus({preventScroll:true});
  msg("Pago registrado");
};
expensePaymentDialog.addEventListener("close",()=>{
  if(expensePaymentDialog.open) return;
  const opener=pendingExpensePayment?.opener;
  pendingExpensePayment=null;
  if(opener?.isConnected && opener.getClientRects().length) opener.focus({preventScroll:true});
});

$("hist").onclick = function(event) {
  const button = event.target.closest("button[data-id]");
  if (!button) return;
  const type = $("gft").value;
  const collection = expenseRecords(type);
  const record = collection.find(item => item.id === Number(button.dataset.id));
  if (!record) return;
  if (button.dataset.a === "e") return openExpense(type, record);
  const opener=button.closest("details")?.querySelector("summary") || button;
  if (button.dataset.a === "p") return openExpensePayment(type, record, opener);
  const id = record.id;
  const marks=type==="personal"?expensePaymentMarks(id):[];
  if(marks.length)return openExpenseMarkDeletion(record,marks,opener);
  const flag=type==="moto"?(record.m?"m":record.t?"t":""):null;
  const linked=flag && S[flag].find(entry=>entry.id===id);
  if(linked) return openLinkedDeletion(record, flag, linked, "expense", opener);
  cdel(button, () => {
    const remove = () => {
      const error=commitRegisterDeletion({type,expenseId:id});
      msg(error || "Gasto borrado");
    };
    if (editingExpense?.id === id && editingExpense.type === type) {
      replaceExpenseDraft(remove, "Al borrar este gasto también se perderán los cambios de la edición.");
    } else remove();
  });
};

$("personal-expense").onclick = () => openExpense("personal");
$("budget-expense-history").onclick = () => {
  $("gft").value="personal";
  $("expense-month-basis").value="budget";
  $("gfm").value=selectedBudgetMonth();
  $("gfc").value="";
  $("expense-search").value="";
  renderHist();
  showTab("gas");
  window.MotoTabs?.select("gas","history");
  $("expense-filters").open=true;
  $("expense-month-basis").focus({preventScroll:true});
};
$("edit-categories").onclick = function() {
  const personal = $("gt").value === "personal";
  showTab(personal ? "bud" : "set");
  if (!personal) $("moto-categories").open = true;
  $(personal ? "personal-categories" : "moto-categories").scrollIntoView({block:"start"});
};
$("cancel-expense").onclick = () => replaceExpenseDraft(
  () => {clearExpenseForm();window.MotoFormDrafts?.clear("expense");}, "Si cancelas la edición, perderás los cambios sin guardar."
);
$("gt").onchange = function() {
  const recent=latestExpenseFor($("gt").value), selected=$("expense-wallet").value;
  refreshExpenseFields(recent?.c||"");
  updateExpenseWallets(selected);
  if(selected && !$("expense-wallet").value) msg("La cuenta elegida ya no está disponible. Revisa el origen del gasto.");
  $("gft").value = $("gt").value;
  renderHist();
};
$("quick-expense").onclick=()=>openExpense("moto");

$("gf").value = motoDay();
$("gfm").value = $("gf").value.slice(0,7);
$("gft").onchange = $("gfm").onchange = renderHist;
const renderExpenseFilter=()=>renderHist();
$("gfc").onchange = $("expense-month-basis").onchange = renderExpenseFilter;
$("expense-search").addEventListener("input",renderExpenseFilter);
for(const [key,step] of [["prev",-1],["next",1]]){
  const button=$("expense-budget-page-"+key);
  button.onclick=()=>{
    expenseHistoryPage+=step;
    renderHist();
    if(button.disabled) $("expense-budget-count").focus({preventScroll:true});
  };
}
$("expense-clear-filters").onclick = () => {
  // Clear the filters within the selected expense type (Moto or Personal).
  $("expense-month-basis").value="date";
  expenseHistoryPage=0;
  $("gfm").value = motoDay().slice(0,7);
  $("gfc").value = "";
  $("expense-search").value = "";
  renderHist();
  $("expense-search").focus();
};

function normalizeDictation(text) {
  return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function dictatedAmount(text) {
  // Refuse signs, alternative ranges, unsupported magnitudes and mixed punctuation
  // before extracting numbers, rather than dropping the qualifiers.
  if(/\b(?:menos|negativ[oa]s?|millon|millones|medio|media)\b|[−﹣－±+]|(?:^|[^a-z0-9])[-–—]\s*(?:[$€]?\s*\d|[a-z]+\s+mil)|\d\s*[-–—/x×%]/i.test(text)) return null;
  if(/\d\s+\d|\b(?:entre|desde)\s+[$€]?\s*\d/.test(text)) return null;
  const units = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve".split(" ");
  const tens = "treinta cuarenta cincuenta sesenta setenta ochenta noventa".split(" ");
  const hundreds = "doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split(" ");
  const unit=word=>word==="un" || word==="una" || word==="veintiun" ? (word==="veintiun"?21:1) : units.indexOf(word);
  const underThousand=words=>{
    if(!words.length) return null;
    if(words.length===1 && /^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(words[0])) return Number(words[0].replace(/\./g,""));
    const rest=words.slice();
    const first=rest[0], base=first==="cien" || first==="ciento" ? 100 :
      hundreds.includes(first) ? (hundreds.indexOf(first)+2)*100 : 0;
    if(base) rest.shift();
    if(!rest.length) return base;
    if(first==="cien") return null;
    if(rest.length===1 && unit(rest[0])>=0) return base+unit(rest[0]);
    const ten=tens.indexOf(rest[0]);
    if(ten>=0 && rest.length===1) return base+(ten+3)*10;
    if(ten>=0 && rest.length===3 && rest[1]==="y" && unit(rest[2])>=1 && unit(rest[2])<=9)
      return base+(ten+3)*10+unit(rest[2]);
    return null;
  };
  const amountOf=words=>{
    const i=words.indexOf("mil");
    if(i<0) return underThousand(words);
    if(i!==words.lastIndexOf("mil")) return null;
    const major=i?underThousand(words.slice(0,i)):1;
    const minor=i===words.length-1?0:underThousand(words.slice(i+1));
    return major!=null && major>0 && minor!=null && minor<1000?major*1000+minor:null;
  };
  const tokens=[...text.matchAll(/\d+(?:[.,]\d+)*|[a-z]+/g)].map(match=>match[0]);
  const isNumber=word=>/^\d/.test(word||"") || unit(word)>=0 || tens.includes(word) ||
    hundreds.includes(word) || ["mil","cien","ciento"].includes(word);
  const groups=[];
  let group=[];
  tokens.forEach((word,i)=>{
    if(isNumber(word) || word==="y" && group.length && isNumber(tokens[i+1])) group.push(word);
    else if(group.length){groups.push(group);group=[];}
  });
  if(group.length) groups.push(group);
  if(groups.length!==1) return null;
  const amount=amountOf(groups[0]);
  return Number.isSafeInteger(amount) && amount>0?amount:null;
}

$("parse-expense").onclick = () => {
  const status = $("dictation-result");
  if (editingExpense) {
    status.textContent = "Termina o cancela la edición antes de dictar un gasto.";
    return;
  }
  const text = normalizeDictation($("expense-dictation").value.trim());
  if (!text) { status.textContent = "Dicta o escribe el gasto."; return; }
  replaceExpenseDraft(() => completeExpenseDictation(text, status),
    "Completar el formulario con el dictado reemplazará lo que escribiste.",{keepDictation:true});
};

function expenseDictationDate(text){
  text=normalizeDictation(text);
  const unresolved=/\b(?:(?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)|anteayer|antier|manana|anoche|(?:hace|pasado|proximo|anterior)\s+\w+|la\s+semana\s+(?:pasada|anterior|proxima)|(?:el\s+)?\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)|(?:el\s+)?dia\s+\d{1,2})\b|\b\d{1,4}[-/.]\d{1,2}(?:[-/.]\d{1,4})?(?!\d)/i;
  // Do not confuse Colombian money grouping (20.000) with a numeric date.
  if(unresolved.test(text) || /\b(?:ayer.*?)\bhoy\b|\bhoy.*?\bayer\b/.test(text))
    return {value:"",followsToday:false};
  const date=motoCivilDate(), yesterday=/\bayer\b/.test(text);
  if(yesterday) date.setDate(date.getDate()-1);
  return {value:iso(date),followsToday:!yesterday};
}
function completeExpenseDictation(text, status) {
  const words = value => normalizeDictation(value).replace(/[^a-z0-9]+/g, " ").trim();
  const sentence = " " + words(text) + " ";
  const contains = name => Boolean(words(name)) && sentence.includes(" " + words(name) + " ");
  const accounts = walletAccounts().filter(account => contains(account.name));
  const explicitTypes = ["personal","moto"].filter(type => contains(type));
  const categories = (explicitTypes.length === 1 ? explicitTypes : ["personal","moto"])
    .flatMap(type => expenseCategories(type).filter(contains).map(name => ({type,name})))
    .sort((a,b) => b.name.length-a.name.length);
  const best = categories[0];
  const category = best && (!categories[1] || words(best.name).includes(words(categories[1].name)) &&
    words(best.name) !== words(categories[1].name)) ? best : null;
  $("gt").value = category?.type || (explicitTypes.length === 1 ? explicitTypes[0] : $("gt").value);
  refreshExpenseFields(category?.name);
  if (!category) $("gc").selectedIndex = -1;
  // Remove matched labels before reading the amount, including numbers in account names.
  let amountText = text.replace(/\b(?:un|una)\b(?!\s+mil\b)/g,"");
  for (const name of [...categories.map(item=>item.name),...accounts.map(account=>account.name)]) {
    amountText = amountText.replace(normalizeDictation(name)," ");
  }
  const amount = dictatedAmount(amountText);
  $("gv").value = amount ? moneyField(amount) : "";
  setExpenseAmountError(amount?"":"No pude confirmar un valor positivo en el dictado. Escríbelo en pesos, por ejemplo 25.000.");
  updateExpenseWallets(accounts.length === 1 ? walletKey(accounts[0].name) : "");
  const spokenDate=expenseDictationDate(text);
  expenseDateFollowsToday=spokenDate.followsToday;
  $("gf").value=spokenDate.value;
  $("expense-budget-next").checked=false;
  if(category) refreshExpenseFields(category.name);
  updateDateWeekday($("gf"));
  showCategoryBalance();
  updateExpensePaymentFields();
  const missing = [!spokenDate.value && "elige la fecha", !category && "categoría", !amount && "valor", accounts.length!==1 && "cuenta"].filter(Boolean);
  status.textContent = missing.length ? "Revisa el formulario. Por completar · " + missing.join(", ") + "." : "Revisa el formulario y toca Guardar gasto.";
  window.MotoFormDrafts?.capture("expense");
}

let expenseRecognition;
$("dictate-expense").onclick = () => {
  const button = $("dictate-expense");
  const panel = $("dictation-panel");
  const status = $("dictation-result");
  if (expenseRecognition) {
    expenseRecognition.stop();
    return;
  }
  if (editingExpense) {
    status.textContent = "Termina o cancela la edición antes de dictar un gasto.";
    return;
  }
  function useKeyboardDictation() {
    panel.hidden = false;
    status.textContent = "Toca el micrófono del teclado para dictar y luego pulsa Completar campos.";
    $("expense-dictation").focus();
  }
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    useKeyboardDictation();
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "es-CO";
  recognition.onresult = event => {
    $("expense-dictation").value = event.results[0][0].transcript;
    $("parse-expense").click();
  };
  recognition.onerror = useKeyboardDictation;
  recognition.onend = () => {
    expenseRecognition = undefined;
    button.textContent = "🎙️ Dictar gasto";
    if (status.textContent === "Escuchando…") status.textContent = "Toca Dictar gasto para volver a intentar.";
  };
  try {
    recognition.start();
    expenseRecognition = recognition;
    panel.hidden = true;
    button.textContent = "■ Detener dictado";
    status.textContent = "Escuchando…";
  } catch {
    useKeyboardDictation();
  }
};
