/* Keep original forms and their listeners in the native Mi moto dialog. */
(() => {
  const dialog=$("moto-panel"), body=$("t-mot"), bar=dialog.querySelector(".moto-panel-bar");
  const originalOpen=openMotoPanel;
  const draw=window.MotoPanelDesign.icon;
  const originalNext=$("mnext").parentElement, originalObligations=$("obl").parentElement;
  const originalFicha=$("moto-ficha"), official=body.querySelector(".official-lookups");
  const register=$("addM").closest("details"), history=$("mhist").closest("details"), parts=$("parts-list").closest("details");
  const editor=$("mk").closest("details"), profile=$("vehicle-profile"), technical=$("vehicle-technical");
  const icon=(name,cls="d-icon")=>draw(name,cls);
  const miniDate=new Intl.DateTimeFormat("es-CO",{day:"numeric",month:"short",year:"numeric"});
  const dateLabel=value=>validISODate(value)?miniDate.format(new Date(value+"T12:00:00")).replaceAll(".",""):"Sin fecha";
  const title=value=>'<h3 class="d-caption">'+value+'</h3>';
  const button=(name,label,kind="")=>'<button class="d-btn '+kind+'" type="button" data-moto-action="'+name+'">'+label+'</button>';
  const routeRow=(iconName,tone,name,label,target,amount)=>'<button type="button" class="d-row" data-moto-action="'+target+'"><span class="d-badge '+tone+'">'+icon(iconName)+'</span><span class="d-row-text"><strong>'+esc(name)+'</strong><small>'+esc(label)+'</small></span>'+(amount?'<span class="d-row-aside ruta-due-amount">'+esc(amount)+'</span>':'')+icon("chev","d-chevron")+'</button>';
  const illustration='<svg class="moto-line-art" viewBox="0 0 220 120" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><defs><pattern id="moto-line-grid" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M16 0H0v16" stroke="currentColor" opacity=".22"/></pattern></defs><rect x="2" y="1" width="215" height="116" fill="url(#moto-line-grid)" stroke="none"/><circle cx="56" cy="90" r="22"/><circle cx="56" cy="90" r="16" opacity=".55"/><circle cx="166" cy="90" r="22"/><circle cx="166" cy="90" r="16" opacity=".55"/><path d="m55 90 33-8 24 10 21-38-35-6-17 19-26 23m24-24 31 10 36-16 20 30m-18-30-9-19-13-4m-7 10 27 3 14 13 13 3m-90-4-24-10-22-2 8-6 25 1 16 8m10 18-1 14 15 7 15-12"/><path d="M22 113h176M16 22h28m-14-7v14M187 28h13m-6.5-6.5v13" opacity=".47"/></svg>';

  dialog.classList.add("d-shell");
  bar.classList.add("d-head");
  const sticky=document.createElement("div");
  sticky.className="d-sticky-head";
  sticky.innerHTML='<div class="d-handle" aria-hidden="true"></div>';
  bar.before(sticky);
  sticky.append(bar);
  bar.insertAdjacentHTML("afterbegin",'<button class="d-back" type="button" id="moto-view-back" aria-label="Volver al resumen" hidden>'+icon("back")+'</button><span class="d-head-text">VEHÍCULO</span>');
  $("moto-close").classList.add("d-close");
  $("moto-close").innerHTML=icon("x");
  body.classList.add("d-main","moto-redesign");
  body.insertAdjacentHTML("afterbegin",'<div id="moto-redesign">'+
    '<div id="moto-main-intro"><div class="moto-hero">'+illustration+
      '<p class="moto-eyebrow" id="moto-hero-overline"></p><h2 class="d-title" id="moto-hero-title"></h2><p class="d-sub" id="moto-hero-info"></p></div>'+
      '<div class="moto-segments" role="group" aria-label="Vistas de Mi moto">'+
      '<button type="button" data-moto-route="summary" aria-controls="moto-view-summary" aria-pressed="true">Resumen</button>'+
      '<button type="button" data-moto-route="maintenance" aria-controls="moto-view-maintenance" aria-pressed="false">Mantenimiento</button>'+
      '<button type="button" data-moto-route="profile" aria-controls="moto-view-profile" aria-pressed="false">Ficha</button></div></div>'+
    '<section id="moto-view-summary" data-moto-view="summary" aria-label="Resumen de la moto">'+
      '<div class="d-grid moto-summary-metrics"><div class="d-card moto-metric-card"><p class="d-card-label">Odómetro</p><div class="d-metric" id="moto-summary-odometer"></div>'+button("odometer","Editar odómetro ›","moto-inline-link")+'</div>'+
      '<div class="d-card moto-metric-card"><p class="d-card-label">Reserva / mes</p><div class="d-metric ruta-reserve-metric" id="ruta-moto-reserve"></div><small class="moto-metric-foot">Estimada</small></div></div>'+
      title("Vencimientos")+'<div class="d-list" id="moto-summary-dates"></div>'+
      '<div class="moto-summary-disclosures"><details class="d-card moto-money-summary ruta-moto-detail"><summary>Detalle de la reserva</summary><div id="moto-summary-reserve"></div></details>'+
      '<details class="d-card ruta-moto-detail"><summary>Próximo servicio</summary><div class="d-metric" id="moto-summary-service"></div><small id="moto-summary-component"></small></details></div>'+
      '<div class="d-grid moto-cta">'+button("register",icon("plus")+" Registrar servicio","d-primary")+button("obligations",icon("shield")+" Ver obligaciones")+'</div>'+
    '</section>'+
    '<section id="moto-view-maintenance" data-moto-view="maintenance" aria-label="Mantenimiento" hidden>'+
      title("Próximos mantenimientos")+'<div id="moto-feature-service" class="d-card"></div>'+
      button("register",icon("plus")+" Registrar mantenimiento","d-primary moto-full")+'<div id="moto-maint-register"></div><div id="moto-maint-next"></div>'+
      title("Historial reciente")+'<div class="d-list" id="moto-feature-history"></div><div id="moto-maint-history"></div>'+
      title("Repuestos y cotizaciones")+'<div id="moto-maint-parts"></div>'+
    '</section>'+
    '<section id="moto-view-profile" data-moto-view="profile" aria-label="Ficha de la moto" hidden>'+
      title("Datos de identificación")+'<div id="moto-profile-data"></div>'+
      '<div class="d-grid moto-cta">'+button("profileEdit",icon("edit")+" Editar ficha","d-primary")+button("copyPlate",icon("card")+" Copiar placa")+'</div>'+
      '<div id="moto-profile-edit"></div>'+title("Más información")+'<div id="moto-profile-more"></div>'+
    '</section>'+
    '<section id="moto-view-obligations" data-moto-view="obligations" aria-label="Obligaciones" hidden>'+
      '<h2 class="d-title" id="moto-obligations-title" tabindex="-1">Obligaciones</h2><p class="d-sub" id="moto-obligation-info">Vencimientos y costos proyectados de la moto.</p>'+
      title("Calendario")+'<div id="moto-obligations-body"></div>'+
    '</section></div>');
  const container=$("moto-redesign");
  const viewMap=new Map([...container.querySelectorAll("[data-moto-view]")].map(node=>[node.dataset.motoView,node]));
  const routeButtons=[...container.querySelectorAll("[data-moto-route]")];
  let active="summary", lastObligationsControl=null;

  const nextDetails=document.createElement("details");
  nextDetails.className="card budget-panel moto-disclosure";
  nextDetails.innerHTML="<summary>Ver todos los mantenimientos pendientes</summary>";
  nextDetails.append($("mnext"));
  originalNext.remove();
  $("moto-maint-next").append(nextDetails);
  for(const [id,node] of [["moto-maint-register",register],["moto-maint-history",history],["moto-maint-parts",parts]]){
    node.classList.add("moto-disclosure");
    $(id).append(node);
  }
  // The main action above the register form is its visual disclosure.
  register.classList.add("moto-register-form");
  register.querySelector("summary").hidden=true;
  const registerButton=container.querySelector('#moto-view-maintenance [data-moto-action="register"]');
  register.id="moto-existing-register";
  registerButton.setAttribute("aria-controls",register.id);
  registerButton.setAttribute("aria-expanded",String(register.open));
  register.addEventListener("toggle",()=>registerButton.setAttribute("aria-expanded",String(register.open)));

  $("moto-profile-data").append(profile);
  $("moto-profile-edit").append(originalFicha);
  $("moto-profile-more").append(technical);
  originalFicha.classList.add("moto-ficha-form");
  originalFicha.querySelector("summary").hidden=true;
  editor.querySelector("summary").hidden=true;
  editor.open=true;
  const editProfileButton=container.querySelector('[data-moto-action="profileEdit"]');
  editProfileButton.setAttribute("aria-controls",originalFicha.id);
  editProfileButton.setAttribute("aria-expanded",String(originalFicha.open));
  originalFicha.addEventListener("toggle",()=>editProfileButton.setAttribute("aria-expanded",String(originalFicha.open)));
  technical.classList.add("card","budget-panel","moto-disclosure");
  official.classList.add("moto-disclosure");
  official.querySelector("summary").textContent="Actualizar con formulario";
  $("copy-plate").hidden=true; // the visible button below calls the existing clipboard operation.
  const officialLinks=document.createElement("details");
  officialLinks.className="card budget-panel moto-disclosure";
  officialLinks.innerHTML="<summary>Consultas oficiales</summary>";
  officialLinks.append($("official-links"),$("official-link-copy"));
  $("moto-profile-more").append(officialLinks,official);
  $("moto-obligations-body").append(originalObligations);
  originalObligations.classList.add("moto-obligation-layout");
  $("vehicle-obligation-heading").classList.add("moto-assistive");
  $("edit-ob").classList.add("d-btn","d-primary","moto-full");
  $("edit-ob").textContent="Editar obligaciones";
  const obligationTotals=document.createElement("div");
  obligationTotals.className="d-card moto-obligation-totals";
  $("obt").before(obligationTotals);
  obligationTotals.append($("obt"),$("vehicle-provision"));

  function show(name,{focus=false}={}){
    if(!viewMap.has(name))return;
    active=name;
    for(const [key,panel] of viewMap)panel.hidden=key!==name;
    for(const control of routeButtons)control.setAttribute("aria-pressed",String(control.dataset.motoRoute===name));
    $("moto-main-intro").hidden=name==="obligations";
    $("moto-view-back").hidden=name!=="obligations";
    dialog.scrollTop=0;
    if(focus && name==="obligations")$("moto-obligations-title").focus({preventScroll:true});
  }
  function openFicha({focus=true,toggle=false}={}){
    const wasEditing=active==="profile" && originalFicha.open;
    if(active!=="profile")show("profile");
    editor.open=true;
    originalFicha.open=!toggle || !wasEditing;
    if(originalFicha.open && focus){
      const input=$("mk");
      input.focus({preventScroll:true});
      input.scrollIntoView({block:"nearest"});
    }
  }
  const setHTML=(id,markup)=>{
    const target=$(id);
    if(target.dataset.template!==markup){
      target.innerHTML=markup;
      target.dataset.template=markup;
    }
  };
  function renderSummary(){
    const moto=S.mo||{}, reading=odometerValue(), next=nextM()[0];
    $("moto-hero-overline").textContent=[moto.marca,moto.cilindraje?moto.cilindraje+" CC":""].filter(Boolean).join(" · ")||"FICHA VEHICULAR";
    $("moto-hero-title").textContent=moto.linea||"Mi vehículo";
    $("moto-hero-info").textContent=[moto.anio?"Modelo "+moto.anio:"",moto.color,moto.servicio].filter(Boolean).join(" · ")||"Agrega los datos de tu moto desde Ficha.";
    $("moto-summary-odometer").innerHTML=reading===null?'<span class="moto-no-data">Sin configurar</span>':cn(reading)+" <em>km</em>";
    let service="—", status="";
    if(next){
      const hasKm=Number.isFinite(next.left) && reading!==null;
      if(((!hasKm)||(next.dleft<0 && next.left>=0)) && Number.isFinite(next.dleft)){
        service=cn(Math.abs(next.dleft))+" <em>"+(Math.abs(next.dleft)===1?"día":"días")+"</em>";
        status=next.dleft<0?"Vencido · ":next.dleft===0?"Vence hoy · ":"";
      }else if(Number.isFinite(next.next)){
        service=cn(hasKm?Math.abs(next.left):next.next)+" <em>km</em>";
        status=hasKm?(next.left<0?"Vencido por kilometraje · ":next.left===0?"Corresponde ahora · ":""):"Al llegar a · ";
      }
    }
    $("moto-summary-service").innerHTML=service;
    $("moto-summary-component").textContent=next?status+next.c:"Sin servicio programado";
    $("moto-feature-service").innerHTML=next?
      '<p class="d-card-label">'+esc(next.c)+'</p><div class="d-metric">'+service+'</div>'+
      (status?'<small>'+esc(status.replace(/ · $/,""))+'</small>':'')+
      (reading!==null && next.next>next.lastKm
        ?'<div class="moto-service-track" aria-hidden="true"><b style="width:'+Math.max(0,Math.min(100,(reading-next.lastKm)/(next.next-next.lastKm)*100))+'%"></b></div>':'')+
      '<small>Último: '+cn(next.lastKm)+' km'+(Number.isFinite(next.next)?' · Próximo: '+cn(next.next)+' km':'')+
      (next.nd?' · '+dateLabel(next.nd):'')+'</small>':
      '<p class="d-sub">Registra un mantenimiento para ver cuándo toca el siguiente.</p>';
    const recent=[...(S.m||[])].filter(record=>validISODate(record.f)).sort((a,b)=>b.f.localeCompare(a.f)||Number(b.id)-Number(a.id))[0];
    $("moto-feature-history").innerHTML=recent?
      '<div class="d-row"><span class="d-badge">'+icon("clock")+'</span><span class="d-row-text"><strong>'+esc(recent.c)+'</strong><small>'+dateLabel(recent.f)+' · '+cn(recent.km)+' km</small></span><span class="d-row-aside">'+cop(Number(recent.v)||0)+'</span></div>':
      '<p class="d-sub moto-empty">Aún no hay servicios registrados.</p>';

    const records=vehicleObligationRecords();
    const explicitlyConfigured=Array.isArray(S.vehicleObligations);
    const dateKey=item=>validISODate(item.date)?item.date:"9999-12-31";
    // Older storage upgrades seeded p27 estimates even on an empty account;
    // do not turn those defaults into obligations without a real plan or date.
    const legacyPlan=Boolean(S.vehiclePlanYear||S.vehiclePlan2027);
    const dueRows=records.filter(item=>explicitlyConfigured || validISODate(item.date) ||
      (Number(item.amount)>0 && (legacyPlan || Number(S.ob?.[OK[item.name]])>0)))
      .sort((a,b)=>dateKey(a).localeCompare(dateKey(b))||a.name.localeCompare(b.name,"es"));
    setHTML("moto-summary-dates",dueRows.length?dueRows.map((item,index)=>{
      const date=item.date;
      const due=validISODate(date)?dd(date):null;
      const mark=occurrenceMark(vehiclePaymentOccurrence(item));
      const hint=mark
        ? "Pagado"+(validISODate(mark.paidAt)?" · "+dateLabel(mark.paidAt):due!==null?" · Vencimiento: "+dateLabel(date):"")
        : due===null?"Fecha por confirmar":due<0?"Vencido · "+dateLabel(date):due===0?"Vence hoy · "+dateLabel(date):dateLabel(date);
      return routeRow(index===0?"shield":"calendar","",item.name==="Seguro"?"Seguro voluntario":item.name,hint,"obligations",cop(Number(item.amount)||0));
    }).join(""):'<p class="d-sub moto-empty">Aún no hay obligaciones registradas.</p>');
    const annual=records.reduce((sum,item)=>sum+(Number(item.amount)||0),0);
    $("ruta-moto-reserve").textContent=dueRows.length?cop(annual/12):"Sin plan";
    const year=S.vehiclePlanYear||(S.vehiclePlan2027?2027:null);
    $("moto-obligation-info").textContent="Vencimientos y costos proyectados"+(year?" para "+year:" de la moto")+".";
    $("moto-summary-reserve").innerHTML=row("Reserva mensual estimada",cop(annual/12))+row("Total proyectado"+(year?" "+year:""),cop(annual));
  }

  const openService=()=>{
    const inMaintenance=active==="maintenance";
    if(!inMaintenance)show("maintenance");
    register.open=!inMaintenance || !register.open;
    if(register.open){
      $("mcmp").focus({preventScroll:true});
      $("mcmp").scrollIntoView({block:"nearest"});
    }
  };
  container.addEventListener("click",event=>{
    const control=event.target.closest("[data-moto-route],[data-moto-action]");
    if(!control)return;
    if(control.dataset.motoRoute)return show(control.dataset.motoRoute);
    switch(control.dataset.motoAction){
      case "register": return openService();
      case "odometer": return openFicha();
      case "profileEdit": {
        const open=originalFicha.open;
        openFicha({focus:false,toggle:true});
        if(!open){$("mp").focus({preventScroll:true});$("mp").scrollIntoView({block:"nearest"});}
        return;
      }
      case "copyPlate":
        // The original Clipboard fallback selects this existing control.
        openFicha({focus:false});
        return $("copy-plate").click();
      case "obligations":
        lastObligationsControl=control.classList.contains("d-row") ? null : control;
        return show("obligations",{focus:true});
    }
  });
  $("moto-view-back").addEventListener("click",()=>{
    show("summary");
    (lastObligationsControl||container.querySelector('#moto-view-summary .moto-cta [data-moto-action="obligations"]'))?.focus({preventScroll:true});
  });
  window.openMotoPanel=function(opener=document.activeElement){
    if(!dialog.open){
      show(opener?.id==="plan-vehicle"?"obligations":opener?.id==="odometer-edit"?"profile":"summary");
      renderSummary();
    }
    originalOpen(opener);
  };

  // Existing renderers are the source of truth. These observations catch local
  // edits, imported backups, payment toggles and remote refreshes alike.
  const observer=new MutationObserver(()=>{if(dialog.open)renderSummary();});
  for(const target of [profile,$("mnext"),$("obl"),$("mhist")])
    observer.observe(target,{childList:true,subtree:true});
  renderSummary();
})();
