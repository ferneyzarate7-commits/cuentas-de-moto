/* Presentation only. These sheets reuse the actual controls and their listeners. */
(() => {
  const closeIcon='<svg class="ruta-mini-icon" aria-hidden="true" width="19" height="19" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>';
  const makeSheet=(id,title,kicker)=>{
    const d=document.createElement("dialog");
    d.id=id;
    d.className="ruta-sheet";
    d.setAttribute("aria-labelledby",id+"-title");
    d.innerHTML='<div class="ruta-sheet-head"><i aria-hidden="true"></i><div><small>'+kicker+'</small><h2 id="'+id+'-title">'+title+'</h2></div><button class="sec ruta-sheet-close" type="button" aria-label="Cerrar '+title.toLocaleLowerCase('es')+'">'+closeIcon+'</button></div>';
    d.querySelector(".ruta-sheet-close").onclick=()=>d.close();
    d.addEventListener("click",event=>{
      if(event.target!==d) return;
      const {left,right,top,bottom}=d.getBoundingClientRect();
      if(event.clientX<left||event.clientX>right||event.clientY<top||event.clientY>bottom)d.close();
    });
    return d;
  };
  const wallet=$("wallet-card"),toggle=$("wallet-toggle");
  const walletSheet=makeSheet("ruta-wallet-sheet","Cuadre de saldos","Inicio");
  wallet.before(walletSheet);
  walletSheet.append(wallet);
  toggle.setAttribute("aria-controls",walletSheet.id);
  toggle.setAttribute("aria-haspopup","dialog");
  toggle.onclick=()=>{
    wallet.hidden=false;
    walletSheet.showModal();
    toggle.setAttribute("aria-expanded","true");
    walletSheet.querySelector(".ruta-sheet-close").focus();
  };
  walletSheet.addEventListener("close",()=>{
    wallet.hidden=true;
    toggle.setAttribute("aria-expanded","false");
    if($("t-ini").classList.contains("on"))toggle.focus({preventScroll:true});
  });
  const agenda=$("next-payment"), origin=$("ruta-payments"), agendaButton=$("ruta-open-agenda");
  const links=origin.querySelector(".payment-links");
  const agendaSheet=makeSheet("ruta-agenda-sheet","Próximos pagos","Inicio");
  origin.after(agendaSheet);
  agendaSheet.append(agenda,links);
  agendaButton.setAttribute("aria-controls",agendaSheet.id);
  agendaButton.setAttribute("aria-expanded","false");
  const overdueButton=$("home-overdue-link");
  let agendaOpener=agendaButton;
  const openAgenda=(opener)=>{
    agendaOpener=opener;
    agendaSheet.scrollTop=0;
    agendaSheet.showModal();
    revealAgendaMonth();
    opener.setAttribute("aria-expanded","true");
    agendaSheet.querySelector(".ruta-sheet-close").focus();
  };
  agendaButton.onclick=()=>openAgenda(agendaButton);
  overdueButton.setAttribute("aria-expanded","false");
  overdueButton.onclick=()=>{
    const month=overdueButton.dataset.dueMonth;
    if(!month) return;
    agendaSelectedMonth=month;
    renderIni();
    openAgenda(overdueButton);
  };
  // Close the top layer before an existing action opens another app route.
  links.addEventListener("click",event=>{
    if(agendaSheet.open && event.target.closest("button"))agendaSheet.close();
  },true);
  agendaSheet.addEventListener("close",()=>{
    agendaOpener.setAttribute("aria-expanded","false");
    if($("t-ini").classList.contains("on")&&!$("moto-panel").open)
      (agendaOpener.hidden?agendaButton:agendaOpener).focus({preventScroll:true});
  });
  const hero=$("home-detail");
  hero.classList.add("ruta-sheet","ruta-detail");
  const expense=$("dictate-expense");
  const dictation=$("dictation-panel");
  const updateDictation=()=>expense.setAttribute("aria-expanded",String(!dictation.hidden));
  updateDictation();
  new MutationObserver(updateDictation).observe(dictation,{attributes:true,attributeFilter:["hidden"]});

  const gear=$("settings-menu").querySelector("summary");
  const glyph=document.createElement("span");
  glyph.innerHTML='<svg class="ruta-gear" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24"><path d="M9.1 4.4 9.5 2h5l.4 2.4 1.7 1 2.3-.8 2.5 4.3-1.9 1.6v2l1.9 1.6-2.5 4.3-2.3-.8-1.7 1-.4 2.4h-5l-.4-2.4-1.7-1-2.3.8-2.5-4.3 1.9-1.6v-2L2.6 8.9l2.5-4.3 2.3.8z"/><circle cx="12" cy="11.5" r="3.25"/></svg>';
  const oldText=[...gear.childNodes].find(n=>n.nodeType===Node.TEXT_NODE && n.textContent.trim());
  if(oldText)oldText.replaceWith(glyph.firstElementChild);
  const raw=$("vehicle-form-text"), preview=$("ruta-form-summary");
  const displayPreview=()=>{
    preview.hidden=true;
    preview.replaceChildren();
    if(!raw.value.trim())return;
    try {
      const result=parseVehicleForm(raw.value,S,OBL,OK);
      const make=[result.mo.marca,result.mo.linea].filter(Boolean).join(" ")||"Ficha de la moto";
      const section=document.createElement("div");
      const label=document.createElement("span");
      label.textContent="Vista previa · todavía no se guardó";
      const title=document.createElement("strong");
      title.textContent=make;
      section.append(label,title);
      const details=document.createElement("ul");
      for(const item of result.vehicleObligations){
        const li=document.createElement("li");
        li.textContent=item.name+" · "+(item.date?fd(item.date):"Sin fecha")+" · "+cop(item.amount);
        details.append(li);
      }
      if(details.childElementCount)section.append(details);
      preview.append(section);
      preview.hidden=false;
    } catch { /* Show validation only from the existing Apply control. */ }
  };
  raw.addEventListener("input",displayPreview);
  $("apply-vehicle-form").addEventListener("click",displayPreview);
  $("replace-vehicle-form").addEventListener("click",displayPreview);
})();
