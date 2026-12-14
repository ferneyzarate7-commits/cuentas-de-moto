(() => {
  const shell = $("settings-menu"), panel = $("t-set"), closeButton = $("settings-close");
  const trigger = shell?.querySelector(":scope > summary");
  const design = window.MotoPanelDesign;
  if (!trigger || !panel || !closeButton || !design || !HTMLDialogElement.prototype.showModal) return;
  const icon = design.icon;
  const accountToggle = $("cloud-account-toggle"), accountPanel = $("cloud-login");
  const accountIcon = (active, cls="d-icon") => '<svg class="'+cls+'" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+
    (active?'<path d="m5 12 4 4L19 6"/>':'<circle cx="12" cy="8" r="3"/><path d="M5 20v-2a7 7 0 0 1 14 0v2"/>')+'</svg>';
  const hasAccount = !!(accountToggle && accountPanel);
  const $node = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const button = (cls, label) => {
    const node = $node("button", cls, label);
    node.type = "button";
    return node;
  };
  const caption = (label) => $node("h3", "d-caption", label);
  const card = (...children) => {
    const node = $node("div", "d-card d-settings-form");
    node.append(...children);
    return node;
  };
  const field = (id) => {
    const input = $(id), label = panel.querySelector('label[for="'+id+'"]');
    const wrapper = $node("div", "d-field");
    wrapper.append(label, input);
    if (!$(id+"-setting-error")?.hidden && $(id+"-setting-error")) wrapper.append($(id+"-setting-error"));
    return wrapper;
  };
  const config = panel.querySelector(".settings-group");
  const categories = $("moto-categories");
  const backup = $("export-full").closest(".settings-group");
  const danger = $("reset-data").closest(".settings-group");
  const restore = $("impb").closest("details");
  const modesHeading = $("comis").previousElementSibling;
  const addAppWrap = $("apn").parentElement;
  const appList = $("apl");
  const originalSave = $("saveS");

  const version = document.querySelector('meta[name="app-version"]')?.content;
  const versionLabel = /^\d+\.\d+(?:\.\d+)?$/.test(version || "") ? "Versión "+version : "Versión sin identificar";
  const routes = {
    acerca: ["Acerca de esta aplicación","","layers",versionLabel],
    cuenta: ["Cuenta y perfil","Administra el acceso a tus datos.","card","Sin sesión"],
    costos: ["Costos de la moto","Define las referencias y cómo se calculan tus costos.","coin","Gasolina, desgaste y gastos fijos"],
    metas: ["Metas","Define los rangos de ingreso bruto para comparar tus jornadas.","trend","Ingreso bruto por km y por hora","green"],
    apps: ["Apps y comisiones","Consulta y cambia el cobro de cada plataforma.","bolt","Tarifa fija o porcentaje por app","violet"],
    categorias: ["Categorías de moto","Organiza los gastos que registras para la moto.","layers","Organiza tus gastos operativos"],
    respaldo: ["Respaldo y exportación","Descarga una copia o recupera tus datos cuando sea necesario.","disk","Copia portátil, CSV y restauración"],
    limpiar: ["Limpiar datos","Este proceso puede borrar información de forma permanente.","trash","Abre la revisión antes de borrar","red"],
  };
  const views = new Map();
  const settingHead = panel.querySelector(".settings-heading");
  const title = $("settings-title");
  const heading = $node("div","d-title-panel");
  title.classList.add("d-title");
  title.tabIndex = -1;
  const subtitle = $node("p","d-sub");
  heading.append(title, subtitle);
  settingHead.remove();
  const head = $node("header","d-head"),
        eyebrow = $node("span","d-head-text"),
        back = button("d-back");
  back.setAttribute("aria-label","Volver a Ajustes");
  back.innerHTML=icon("back");
  closeButton.classList.add("d-close");
  closeButton.innerHTML=icon("x");
  head.append(back, eyebrow, closeButton);
  const dialog = $node("dialog","d-shell d-settings-shell");
  dialog.id = "settings-dialog";
  dialog.setAttribute("aria-labelledby","settings-title");
  trigger.setAttribute("aria-controls",dialog.id);
  panel.removeAttribute("role");
  panel.removeAttribute("aria-modal");
  panel.removeAttribute("aria-labelledby");
  panel.classList.add("d-main");
  const sticky=$node("div","d-sticky-head");
  sticky.append($node("div","d-handle"),head);
  dialog.append(sticky,panel);
  document.body.append(dialog);
  panel.prepend(heading);

  function routeView(key, node=$node("section", "d-settings-view")) {
    node.classList.add("d-settings-view");
    node.dataset.settingsView = key;
    views.set(key,node);
    return node;
  }
  const index=routeView("index");
  const menuButtons = new Map();
  function item(key) {
    const [name,,symbol,hint,tone=""]=routes[key], node=button("d-row");
    node.dataset.settingsRoute=key;
    node.innerHTML='<span class="d-badge '+tone+'">'+icon(symbol)+'</span>'+
      '<span class="d-row-text"><strong>'+name+'</strong><small>'+hint+'</small></span>'+icon("chev","d-chevron");
    menuButtons.set(key,node);
    return node;
  }
  const list = (...children) => {
    const node=$node("div","d-list");
    node.append(...children);
    return node;
  };
  const accountRoute = hasAccount ? item("cuenta") : null;
  if (hasAccount) {
    const view = routeView("cuenta", accountPanel);
    panel.append(view);
    accountToggle.hidden = true;
    accountToggle.setAttribute("aria-hidden","true");
    const badge = $node("span","settings-session-badge");
    badge.setAttribute("aria-hidden","true");
    trigger.classList.add("settings-with-session");
    trigger.append(badge);
    let lastActive;
    const renderSession = () => {
      const active = accountToggle.dataset.session === "active";
      const status = active ? "Sesión iniciada" : "Sin sesión";
      const label = "Ajustes · "+status;
      trigger.dataset.session = active ? "active" : "signed-out";
      trigger.setAttribute("aria-label",label);
      trigger.title = label;
      badge.innerHTML = accountIcon(active);
      accountRoute.dataset.session = trigger.dataset.session;
      accountRoute.querySelector(".d-badge").innerHTML = active ? icon("shield") : accountIcon(false);
      accountRoute.querySelector(".d-row-text small").textContent = status;
      if (current === "cuenta") {
        subtitle.textContent = status;
        if (dialog.open && lastActive!==undefined && active!==lastActive &&
            !accountPanel.contains(document.activeElement)) {
          const target = active ? $("profile-management").querySelector("summary") : $("cloud-email");
          target.focus({preventScroll:true});
        }
      }
      lastActive=active;
    };
    new MutationObserver(renderSession).observe(accountToggle,{attributes:true,attributeFilter:["data-session"]});
    // Delay initialization until the route state has been declared below.
    queueMicrotask(renderSession);
    index.append(caption("Cuenta"),list(accountRoute));
  }
  index.append(
    caption("Operación"),list(...["costos","metas","apps","categorias"].map(item)),
    caption("Datos"),list(item("respaldo")),
    caption("Zona de riesgo"),list(item("limpiar")),
    list(item("acerca"))
  );

  const versionText=$node("strong",null,versionLabel);
  versionText.id="settings-app-version";
  routeView("acerca").append(card($node("div",null,"Mi Moto"),versionText));
  panel.append(views.get("acerca"));

  const costs=routeView("costos"), metas=routeView("metas"), apps=routeView("apps");
  const saveCosts=button("d-btn d-primary d-full","Guardar costos");
  saveCosts.id="settings-save-costs";
  const saveGoals=button("d-btn d-primary d-full","Guardar metas");
  saveGoals.id="settings-save-goals";
  const saveApps=button("d-btn d-primary d-full","Guardar comisiones");
  saveApps.id="settings-save-commissions";
  const saveErrors=new Map([
    ["costos",saveCosts],["metas",saveGoals],["apps",saveApps]
  ].map(([key,control])=>{
    const notice=$node("p","audit2-storage-error");
    notice.id="settings-"+key+"-storage-error";
    notice.setAttribute("role","alert");
    notice.hidden=true;
    return [key,{control,notice}];
  }));
  const showSettingsSaveError=(key,message="")=>{
    const item=saveErrors.get(key);
    if(!item) return;
    const {control,notice}=item;
    if(!notice.isConnected) control.after(notice);
    notice.textContent=message;
    notice.hidden=!message;
  };
  const costDraft=new Map();
  const costFields=["sg","sk","sm","sgm","smm","sfm"];
  const discardCosts=button("d-btn d-full","Descartar borrador de costos");
  discardCosts.hidden=true;
  window.MotoCostDraft={
    restore(){for(const [id,value] of costDraft) $(id).value=value;},
    clear(){costDraft.clear();discardCosts.hidden=true;}
  };
  discardCosts.onclick=()=>{window.MotoCostDraft.clear();renderSet();};
  for(const id of costFields) for(const event of ["input","change"]) $(id).addEventListener(event,()=>{
    costDraft.set(id,$(id).value);
    discardCosts.hidden=false;
  });
  costs.append(caption("Referencias de operación"),card(...["sg","sk","sm"].map(field)),
    caption("Método aplicado"),card(...["sgm","smm","sfm"].map(field)),saveCosts,discardCosts,$("cpk"));
  metas.append(caption("Ingreso bruto por km"),card($("smeta").closest("fieldset")),
    caption("Ingreso bruto por hora"),card($("smeta-hour").closest("fieldset")),
    saveGoals,$node("p","d-footer","La meta diaria del mes se consulta en Presupuesto."));
  // Keep the original inputs and listeners, and progressively disclose each app's pair of controls.
  const commissionList=$("comis");
  commissionList.classList.remove("row");
  commissionList.classList.add("d-commission-list");
  const manage=$node("details","d-settings-extra");
  const manageSummary=$node("summary","d-settings-summary","Agregar o quitar aplicación");
  manage.append(manageSummary, addAppWrap,appList);
  modesHeading.remove();
  apps.append(caption("Aplicaciones"),commissionList,saveApps,manage);
  originalSave.hidden=true;
  config.querySelector(":scope > summary").hidden=true;
  config.open=true;
  config.append(costs,metas,apps);
  config.classList.add("d-settings-operation");

  function styleLegacy(node,key){
    node.querySelector(":scope > summary").hidden=true;
    node.classList.add("d-settings-legacy");
    routeView(key,node);
  }
  styleLegacy(categories,"categorias");
  styleLegacy(backup,"respaldo");
  styleLegacy(danger,"limpiar");
  categories.querySelector(":scope > summary").after(caption("Categorías activas"));
  categories.append($node("p","d-footer","Quitar una categoría no borra sus gastos históricos."));
  const exportBox=$("export-full").parentElement;
  const downloadCSV=$("csv");
  const exportNote=exportBox.querySelector("p");
  downloadCSV.textContent="Descargar CSV de movimientos";
  exportBox.append(downloadCSV);
  exportBox.classList.add("d-backup-buttons");
  restore.classList.add("d-settings-extra");
  restore.querySelector(":scope > summary").textContent="Restaurar un respaldo";
  const copySection=list($("exp"),$("bk"));
  copySection.classList.add("d-backup-buttons");
  backup.querySelector(":scope > summary").after(caption("Descargar"));
  restore.before(caption("Copiar o recuperar"),copySection);
  exportNote.classList.add("d-alert");
  backup.append(exportNote);
  const seeBackup=button("d-btn d-full","Ir a respaldos");
  seeBackup.dataset.settingsRoute="respaldo";
  const warning=danger.querySelector(":scope > p.mute");
  warning.classList.add("d-alert");
  warning.after(seeBackup,caption("Alcance del borrado"));
  $("reset-scope").previousElementSibling?.classList.add("d-settings-direct-label");
  $("reset-data").classList.add("d-btn","d-full");
  const dangerNote=$node("p","d-footer","Nada se elimina en este paso. La confirmación final exige escribir BORRAR.");
  danger.append(dangerNote);
  panel.insertBefore(index,config);

  let current="index", opener=null, closing=false;
  function disarmReset(){
    if (!$("reset-confirmation").hidden) {
      $("reset-confirmation").hidden=true;
      $("reset-word").value="";
      $("reset-confirm").disabled=true;
    }
  }
  function navigate(key,{focus=true}={}){
    if (!views.has(key)) key="index";
    if(current==="limpiar"&&key!==current) disarmReset();
    if(current==="cuenta" && key!==current){
      for(const id of ["cloud-password","profile-new-password","profile-confirm-password"]) $(id).value="";
      $("profile-management").open=false;
    }
    current=key;
    const selected=views.get(key);
    for(const [route,node] of views){
      node.hidden=route!==key;
      if(node.tagName==="DETAILS" && route!==key && node.open) node.open=false;
    }
    if(selected.tagName==="DETAILS") selected.open=true;
    config.hidden=!["costos","metas","apps"].includes(key);
    if(!config.hidden) config.open=true;
    title.textContent=routes[key]?.[0] || "Ajustes";
    subtitle.textContent=key==="cuenta"
      ? (accountToggle.dataset.session==="active" ? "Sesión iniciada" : "Sin sesión")
      : routes[key]?.[1] || "Configura cómo calculas la operación y administras tus datos.";
    eyebrow.textContent=key==="index"?"CONFIGURACIÓN":
      "AJUSTES / "+(key==="cuenta"?"CUENTA":key==="respaldo"?"DATOS":key==="limpiar"?"ZONA DE RIESGO":key==="acerca"?"ACERCA DE":"OPERACIÓN");
    back.hidden=key==="index";
    dialog.scrollTop=0;
    if(focus && dialog.open) title.focus({preventScroll:true});
  }
  function open(request="index",source=document.activeElement){
    if(!dialog.open){
      opener=source instanceof HTMLElement && source!==document.body && !dialog.contains(source)?source:trigger;
      if(!shell.open) shell.open=true;
      trigger.setAttribute("aria-expanded","true");
      dialog.showModal();
    }
    navigate(request,{focus:false});
    closeButton.focus({preventScroll:true});
  }
  function finish(){
    if(dialog.open || !closing) return;
    closing=false;
    if(shell.open) shell.open=false;
    trigger.setAttribute("aria-expanded","false");
    disarmReset();
    navigate("index",{focus:false});
    if(opener?.isConnected && opener.getClientRects().length) opener.focus({preventScroll:true});
    else trigger.focus({preventScroll:true});
    opener=null;
  }
  function shut(){
    if(!dialog.open) return;
    closing=true;
    dialog.close();
    finish();
  }
  window.MotoSettingsRedesign={open, navigate};
  // Keep old #settings-menu.open as a compatible bridge for showTab('set')
  // and the existing Gastos shortcut, without two competing focus traps.
  shell.addEventListener("toggle",()=>{
    if(shell.open && !dialog.open) {
      const pending=[...views].find(([name,node])=>name!=="index"&&node.tagName==="DETAILS"&&node.open);
      open(pending?.[0] || "index");
    } else if(!shell.open && dialog.open) shut();
  });
  // Safari may not focus a tapped button before its handler runs. Remember
  // the visible Gastos shortcut explicitly, so closing returns there.
  $("edit-categories").addEventListener("click",event=>{
    if($("gt").value==="moto") open("categorias",event.currentTarget);
  });
  for(const key of ["categorias","respaldo","limpiar"]){
    const node=views.get(key);
    node.addEventListener("toggle",()=>{
      if(shell.open && node.open && current!==key){
        if (!dialog.open) open(key);
        else navigate(key);
      }
    });
  }
  back.addEventListener("click",()=>{
    const last=current;
    navigate("index",{focus:false});
    menuButtons.get(last)?.focus({preventScroll:true});
  });
  panel.addEventListener("click",event=>{
    const control=event.target.closest("[data-settings-route]");
    if(control) navigate(control.dataset.settingsRoute);
  });
  closeButton.onclick=shut;
  dialog.addEventListener("cancel",event=>{event.preventDefault();shut();});
  dialog.addEventListener("close",()=>{
    if(dialog.open || (!closing && !shell.open && !opener)) return;
    closing=true;
    finish();
  });
  dialog.addEventListener("click",event=>{
    if(event.target!==dialog) return;
    const rect=dialog.getBoundingClientRect();
    if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom) shut();
  });
  function detailsFor(fieldNode){
    const details=fieldNode?.closest(".d-commission-item");
    if(details) details.open=true;
  }
  const settingsFields=(node)=>[...node.querySelectorAll("input,select")].filter(field=>field.id);
  function stagedSave(key,changes,{freeze=false}={}){
    // "Guardar" only commits the current view. Preserve edits in other views
    // while the existing global renderer refreshes derived values.
    const draft=[...views].filter(([name])=>["metas","apps"].includes(name)&&name!==key)
      .flatMap(([,node])=>settingsFields(node).map(field=>[field.id,field.value]));
    const openApps=[...commissionList.querySelectorAll("details[open]")].map(item=>item.dataset.app);
    const oldSettings=S.s, oldEntries=S.d;
    if(freeze){
      S.d=oldEntries.map(entry=>({...entry}));
      freezeLegacyCommissions();
    }
    S.s={...oldSettings,...changes};
    if(!save({requireLocal:true})){
      S.s=oldSettings;
      if(freeze)S.d=oldEntries;
      showSettingsSaveError(key,"No se pudieron guardar los ajustes. Tus cambios siguen en el formulario; vuelve a intentar.");
      return;
    }
    showSettingsSaveError(key);
    if(key==="costos") window.MotoCostDraft.clear();
    all();
    decorateApps();
    for(const [id,value] of draft){
      const field=$(id);
      if(!field || field.value===value) continue;
      field.value=value;
      if(field.matches("#comis select")) field.dispatchEvent(new Event("change",{bubbles:true}));
    }
    for(const node of commissionList.querySelectorAll(".d-commission-item")){
      node.open=openApps.includes(node.dataset.app);
    }
    renderAppSummaries();
    if(key==="apps")saveApps.focus({preventScroll:true});
    msg("Ajustes guardados");
  }
  function validateMoney(ids){
    let invalid=null;
    for(const id of ids){
      const field=$(id), error=settingMoneyError(field);
      setSettingFieldError(field,error);
      if(error&&!invalid)invalid=field;
    }
    invalid?.focus();
    return !invalid;
  }
  saveCosts.onclick=()=>{
    if(!validateMoney(["sg","sm"])) return;
    const galon=positivePesos($("sg").value), mant=positivePesos($("sm").value), kmgal=decimalInput($("sk").value);
    const kmError=kmgal===null?"Escribe los kilómetros por galón como un número válido.":
      galon>0&&kmgal===0?"Escribe un rendimiento mayor que cero cuando registres el precio del galón.":"";
    setSettingFieldError($("sk"),kmError);
    if(kmError){$("sk").focus();return;}
    stagedSave("costos",{galon,mant,kmgal,gmode:$("sgm").value,mmode:$("smm").value,fmode:$("sfm").value});
  };
  saveGoals.onclick=()=>{
    const ids=["smeta","smeta-max","smeta-hour","smeta-hour-max"];
    if(!validateMoney(ids))return;
    const rates=ids.map(id=>positivePesos($(id).value));
    let invalid=null;
    for(const i of [0,2]){
      if(rates[i]<=0){
        const field=$(ids[i]);
        setSettingFieldError(field,"El mínimo debe ser mayor que cero.");
        invalid ||= field;
      } else if(rates[i+1]<=rates[i]){
        const field=$(ids[i+1]);
        setSettingFieldError(field,"El máximo debe ser mayor que el mínimo.");
        invalid ||= field;
      }
    }
    if(invalid){invalid.focus();return;}
    stagedSave("metas",{rateRanges:rates,meta:rates[0],metaHora:rates[2]});
  };
  saveApps.onclick=()=>{
    // Open malformed app rows first so the legacy validator can focus its
    // first invalid control and users can see what to correct.
    for(const app of APPS){
      const field=$("cp_"+app), fixed=$("cm_"+app).value==="fix";
      const parsed=fixed?positivePesos(field.value):decimalInput(field.value);
      if(parsed===null||(!fixed&&parsed>100))detailsFor(field);
    }
    const values=getCom();
    if(values)stagedSave("apps",values,{freeze:true});
  };
  function renderAppSummaries(){
    for(const card of commissionList.querySelectorAll(".d-commission-item")){
      const app=card.dataset.app, fixed=$("cm_"+app)?.value==="fix";
      const amount=$("cp_"+app)?.value || "0";
      card.querySelector("[data-mode]").textContent=fixed?"Comisión fija por día":"Comisión porcentual";
      card.querySelector("[data-amount]").textContent=amount+(fixed?"":" %");
    }
  }
  function decorateApps(){
    for(const app of APPS){
      const type=$("cm_"+app), source=type?.parentElement;
      if(!source || source.closest(".d-commission-item"))continue;
      const item=$node("details","d-commission-item");
      item.dataset.app=app;
      const summary=$node("summary","d-row");
      summary.innerHTML='<span class="d-badge violet">'+icon("bolt")+'</span><span class="d-row-text"><strong></strong><small data-mode></small></span><span class="d-row-aside" data-amount></span>'+icon("chev","d-chevron");
      summary.querySelector("strong").textContent=app;
      item.append(summary);
      source.replaceWith(item);
      source.classList.add("d-app-fields");
      item.append(source);
    }
    renderAppSummaries();
  }
  commissionList.addEventListener("change",renderAppSummaries);
  commissionList.addEventListener("input",renderAppSummaries);
  new MutationObserver(()=>{
    if([...commissionList.children].some(node=>!node.classList.contains("d-commission-item")))decorateApps();
  }).observe(commissionList,{childList:true});
  decorateApps();
  navigate("index",{focus:false});
})();
