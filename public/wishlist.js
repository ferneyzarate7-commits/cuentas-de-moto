(() => {
  "use strict";
  const M=MotoWishlistModel, open=$("wishlist-open"), title=$("wishlist-caption");
  const data=()=>M.valid(S.wishlist)?S.wishlist:M.empty();
  const active=item=>item.bought===undefined;
  const sum=values=>values.reduce((a,b)=>a+b,0);
  const key=a=>walletKey(a.name);
  const eligible=()=>walletAccounts().filter(a=>a&&typeof a.name==="string"&&key(a).length>0&&key(a).length<=200&&Number.isSafeInteger(a.balance));
  const signature=accounts=>JSON.stringify(accounts.map(a=>[key(a),a.balance]).sort((a,b)=>a[0].localeCompare(b[0])));
  const matchesMonth=(f,month)=>validISODate(f)&&f.slice(0,7)<=month;
  function finances(list=data(),homeAvailable){
    const now=motoCivilDate(), today=iso(now), month=today.slice(0,7), accounts=eligible().filter(a=>list.liquid.includes(key(a)));
    const confirmed=accounts.length>0 && accounts.length===list.liquid.length &&
      list.checked?.date===today && list.checked.signature===signature(accounts);
    const available=typeof homeAvailable==="number"?homeAvailable:openingBalance(month)+calc([month+"-01",today,1]).cashMovement;
    // Use the same persisted due dates, balances and marks as Agenda. Include
    // outstanding prior months and all payments of this month, not next month.
    const agenda=nextBudgetPayment(now).filter(p=>
      p.amount>0&&matchesMonth(p.date,month)&&!isMarked(p));
    const covered=new Set(agenda.filter(p=>p.kind!=="vehicle").map(p=>
      JSON.stringify([p.name,p.kind==="cycle"?p.date:p.date.slice(0,7)])));
    const scheduled=S.b.e.filter(e=>!expenseWasPaid(e,today)&&
      (matchesMonth(e.f,month)||expenseBudgetMonth(e)===month));
    const dueMoto=S.g.filter(e=>!expenseWasPaid(e,today)&&matchesMonth(e.f,month));
    const paid=new Map(), pendingFlex=new Map(), flexCategory=name=>!categorySchedule(name,month).fixed;
    for(const e of S.b.e) if(expenseBudgetMonth(e)===month&&expenseWasPaid(e,today))
      paid.set(e.c,(paid.get(e.c)||0)+e.v);
    const pendingFixed=[...agenda];
    for(const e of scheduled){
      // Unconfirmed old debits block recommendations but are not subtracted twice.
      if(!flexCategory(e.c)||e.paymentState==="legacy-debit"){
        const byMonth=JSON.stringify([e.c,expenseBudgetMonth(e)]);
        const byDay=JSON.stringify([e.c,e.scheduledFor||e.f]);
        if(!covered.has(byMonth)&&!covered.has(byDay)){
          pendingFixed.push({name:e.c,amount:e.v,extra:true,date:e.f});
        }
      }else pendingFlex.set(e.c,(pendingFlex.get(e.c)||0)+e.v);
    }
    for(const e of dueMoto)pendingFixed.push({name:e.c,amount:e.v,extra:true,date:e.f});
    const flexible=sum([...new Set([...Object.keys(S.b.cat),...pendingFlex.keys()])].filter(flexCategory)
      .map(name=>Math.max(0,categoryPlan(name,month)-(paid.get(name)||0),pendingFlex.get(name)||0)));
    const allocated=sum(list.items.filter(active).map(item=>item.saved));
    const cap=M.capacity({available,liquid:sum(accounts.map(a=>a.balance)),legacy:expenseLegacyDebitTotal(),
      flexible,allocated,cushion:list.cushion,obligations:pendingFixed.length,
      provisional:!confirmed||Boolean(conflict||localSaveFailed||(!portable&&cloudUser&&!navigator.onLine)||
        (S.wishlist!==undefined&&!M.valid(S.wishlist)))});
    return {...cap,accounts,confirmed,available,flexible,allocated,today,month,pendingFixed};
  }

  const closeIcon='<svg class="ruta-mini-icon" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>';
  const dialog=document.createElement("dialog");
  dialog.id="wishlist-dialog";dialog.className="ruta-sheet wishlist-sheet";
  dialog.setAttribute("aria-labelledby","wishlist-heading");
  dialog.innerHTML=`
    <header class="ruta-sheet-head"><i aria-hidden="true"></i><div><small id="wishlist-kicker">Inicio</small><h2 id="wishlist-heading" tabindex="-1">Lista secreta</h2></div>
      <button class="sec ruta-sheet-close" type="button" id="wishlist-close" aria-label="Cerrar Lista secreta">${closeIcon}</button></header>
    <div id="wishlist-list-view">
      <section class="wishlist-funds" aria-labelledby="wishlist-free-label"><div><small id="wishlist-free-label">Plata libre</small>
        <strong id="wishlist-free"></strong></div><button type="button" class="sec" id="wishlist-settings">Configurar</button>
        <p id="wishlist-funds-note"></p><details id="wishlist-details"><summary>Ver cálculo</summary><dl id="wishlist-breakdown"></dl>
          <p class="mute">La app usa el menor valor entre el disponible del mes ajustado y el saldo de las cuentas confirmadas. Una meta no gasta dinero hasta registrar la compra.</p></details>
      </section>
      <div class="wishlist-toolbar"><h3>Mis deseos</h3><button id="wishlist-add" type="button">＋ Agregar</button></div>
      <div id="wishlist-items"></div>
    </div>
    <form id="wishlist-form" class="wishlist-form" hidden novalidate>
      <p class="mute wishlist-form-context" id="wishlist-form-note"></p>
      <div id="wish-edit-fields">
        <label for="wish-name">Nombre</label><input id="wish-name" maxlength="80" placeholder="Ej. Lavadora" autocomplete="off">
        <div class="wishlist-row"><div><label for="wish-price">Precio estimado (COP)</label><input id="wish-price" inputmode="numeric" placeholder="1.200.000"></div>
        <div><label for="wish-priority">Prioridad</label><select id="wish-priority"><option value="1">Alta</option><option value="2">Media</option><option value="3">Baja</option></select></div></div>
      </div>
      <div id="wish-config-fields">
        <label for="wish-cushion">Colchón que quieres conservar (COP)</label><input id="wish-cushion" inputmode="numeric" placeholder="0">
        <fieldset><legend>Cuentas con plata disponible hoy</legend><div id="wish-accounts"></div></fieldset>
        <p class="mute">Marca solo efectivo o cuentas desde las que puedes pagar. No marques cupos de tarjeta ni saldos que todavía no puedes retirar.</p>
      </div>
      <div id="wish-saving-fields">
        <label for="wish-direction">Movimiento</label><select id="wish-direction"><option value="add">Apartar ahorro</option><option value="release">Liberar ahorro</option></select>
        <label for="wish-amount">Monto (COP)</label><input id="wish-amount" inputmode="numeric">
      </div>
      <div id="wish-buy-fields">
        <label for="wish-actual">Lo que pagaste (COP)</label><input id="wish-actual" inputmode="numeric">
        <label for="wish-wallet">Cuenta de pago</label><select id="wish-wallet"></select>
        <label for="wish-category">Categoría del gasto</label><select id="wish-category"></select>
        <p class="mute">Se registra un gasto personal y se descuenta de la cuenta elegida. No se hace ningún pago desde la app.</p>
      </div>
      <p id="wish-error" role="alert" class="audit2-field-error" hidden></p>
      <footer class="wishlist-form-footer">
        <p id="wish-draft-status" class="mute" role="status"></p>
        <button type="button" class="sec" id="wish-back">‹ Volver</button><button type="submit" id="wish-save">Guardar</button>
      </footer>
    </form>`;
  open.after(dialog);
  let mode="list", selected=null, original=null, accountBaseline="", formBaseline=null;
  const form=$("wishlist-form");
  const formFields=()=>{
    const fieldSet=form.querySelector(':scope > div:not([hidden])');
    return fieldSet ? JSON.stringify([...fieldSet.querySelectorAll("input,select")].map(el=>
      [el.id,el.value,el.type==="checkbox"?el.checked:null])) : null;
  };
  const hasDraft=()=>mode!=="list" && formBaseline!==null && formBaseline!==formFields();
  function refreshDraftStatus(){
    const label=hasDraft()?"Cambios sin guardar":"";
    if($("wish-draft-status").textContent!==label)$("wish-draft-status").textContent=label;
  }
  form.addEventListener("input",refreshDraftStatus);
  form.addEventListener("change",refreshDraftStatus);
  const confirmDiscard=()=>!hasDraft()||window.confirm("Tienes cambios sin guardar en Lista secreta. ¿Quieres descartarlos?");
  const priceText=amount=>cop(amount);
  const priorities=["","Alta","Media","Baja"];
  const failure=message=>{const p=$("wish-error");p.textContent=message;p.hidden=!message;};
  const amount=(id,zero=false)=>{
    const raw=$(id).value.trim();
    return zero&&(!raw||raw==="0"||raw==="$0")?0:parseExpenseAmount(raw);
  };
  const currentItem=()=>data().items.find(item=>item.id===selected);
  const availableFor=(s,i)=>Math.max(0,s.base-s.reserved+i.saved);
  const maxPurchase=(s,i)=>s.gate?0:Math.min(availableFor(s,i),Math.max(0,...s.accounts.map(a=>a.balance)));
  const stamp=(list,accounts,today)=>({...list,checked:accounts.length?{date:today,signature:signature(accounts)}:null});

  function refresh(homeAvailable){
    const list=data(), s=finances(list,homeAvailable);
    title.textContent=s.gate==="budget"?"Pagos por cubrir":s.gate==="unavailable"?"Deseos y metas de ahorro":cop(s.free)+" de plata libre";
    if(!dialog.open||mode!=="list")return;
    $("wishlist-free").textContent=s.gate?"—":cop(s.free);
    $("wishlist-funds-note").textContent=s.gate==="budget"?"Ponte al día con los pagos pendientes o vencidos antes de comprar.":
      s.gate==="unavailable"?(s.confirmed?"No se puede confirmar tu plata libre con el estado actual de los datos.":"Confirma hoy los saldos que sí puedes usar."):"Después de tus pagos, presupuesto y reservas.";
    $("wishlist-settings").textContent=s.confirmed?"Configurar":"Confirmar saldos";
    const lines=[
      ["Disponible del mes",cop(s.available)],["Saldos confirmados",s.confirmed?cop(sum(s.accounts.map(a=>a.balance))):"—"],
      ["Presupuesto flexible restante",cop(s.flexible)],["Colchón",cop(list.cushion)],["Ahorro para deseos",cop(s.allocated)]
    ];
    if(expenseLegacyDebitTotal())lines.splice(1,0,["Débitos anteriores por confirmar",cop(expenseLegacyDebitTotal())]);
    $("wishlist-breakdown").innerHTML=lines.map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+v+'</dd></div>').join("");
    if(s.pendingFixed.length)$("wishlist-breakdown").insertAdjacentHTML("beforeend",
      '<div><dt>Pagos por cubrir</dt><dd>'+esc([...new Set(s.pendingFixed.map(p=>p.name))].slice(0,8).join(", "))+
      (new Set(s.pendingFixed.map(p=>p.name)).size>8?"…":"")+"</dd></div>");
    const items=list.items.filter(active).sort((a,b)=>a.priority-b.priority||a.name.localeCompare(b.name,"es"));
    const affordable=items.filter(i=>maxPurchase(s,i)>=i.price).length;
    const html=(affordable>1?'<p class="mute wishlist-multiple">Cada opción se calcula por separado, no como compra conjunta.</p>':"")+
      (items.length?items.map(i=>{
        const enough=maxPurchase(s,i)>=i.price;
        const status=s.gate==="budget"?"Pagos pendientes":enough?"Te alcanza":i.saved?"Ahorrando":s.gate?"Saldo sin confirmar":"Todavía no alcanza";
        return '<article class="wish-item"><div class="wish-item-heading"><div><h4>'+esc(i.name)+'</h4><small>Prioridad '+priorities[i.priority]+'</small></div><strong>'+priceText(i.price)+'</strong></div>'+
          '<div class="wish-item-meta"><span>'+cop(i.saved)+' ahorrados</span><span'+(enough?' class="wish-ready"':'')+'>'+status+'</span></div>'+
          '<progress value="'+i.saved+'" max="'+i.price+'" aria-label="'+esc("Ahorro para "+i.name)+'"></progress>'+
          '<div class="wish-item-actions"><button type="button" class="sec" data-wish="edit" data-id="'+i.id+'">Editar</button>'+
          '<button type="button" class="sec" data-wish="saving" data-id="'+i.id+'">Ahorro</button>'+
          '<button type="button" data-wish="buy" data-id="'+i.id+'" '+(maxPurchase(s,i)>0?"":"disabled")+'>'+ (enough?"Registrar compra":"Compré por menos")+'</button></div></article>';
      }).join(""):'<p class="mute wishlist-multiple">Agrega lo que te gustaría comprar. Los nombres no aparecen en Inicio.</p>')+
      (list.items.some(i=>!active(i))?'<details class="wishlist-history"><summary>Compras registradas</summary>'+
        list.items.filter(i=>!active(i)).slice().reverse().map(i=>{
          const e=S.b.e.find(e=>e.id===i.bought&&e.wishId===i.id);
          return '<div><strong>'+esc(i.name)+'</strong><small>'+ (e?cop(e.v)+' · '+esc(fd(e.f)):"El gasto ya no aparece en Movimientos")+'</small>'+
            (e?'':'<button type="button" class="sec" data-wish="reopen" data-id="'+i.id+'">Volver a mis deseos</button>')+'</div>';
        }).join("")+"</details>":"");
    const container=$("wishlist-items");
    if(container._last!==html){container._last=html;container.innerHTML=html;}
  }
  function showList(focusId){
    mode="list"; selected=null;original=null;accountBaseline="";formBaseline=null;refreshDraftStatus();
    $("wishlist-form").hidden=true;$("wishlist-form").reset();failure("");
    $("wishlist-list-view").hidden=false;$("wishlist-kicker").textContent="Inicio";
    $("wishlist-heading").textContent="Lista secreta";refresh();
    if(dialog.open)(focusId?document.querySelector('#wishlist-items [data-wish="edit"][data-id="'+focusId+'"]')||$("wishlist-heading"):$("wishlist-heading")).focus({preventScroll:true});
  }
  function showForm(next,item){
    const list=data(), s=finances(list);
    mode=next;selected=item?.id||null;original=item?JSON.stringify(item):null;
    $("wishlist-form").reset();failure("");
    $("wishlist-list-view").hidden=true;$("wishlist-form").hidden=false;
    $("wishlist-kicker").textContent="Lista secreta";
    $("wishlist-heading").textContent=({edit:item?"Editar deseo":"Nuevo deseo",config:"Configurar plata libre",saving:"Ahorro",buy:"Registrar compra"})[mode];
    for(const [k,id] of Object.entries({edit:"wish-edit-fields",config:"wish-config-fields",saving:"wish-saving-fields",buy:"wish-buy-fields"}))$(id).hidden=mode!==k;
    $("wish-save").textContent=mode==="buy"?"Confirmar gasto":mode==="config"?"Guardar y confirmar": "Guardar";
    $("wishlist-form-note").textContent=mode==="buy"?item.name+" · Hasta "+cop(maxPurchase(s,item))+" según tus saldos y reservas.":
      mode==="saving"?item.name+" · "+cop(item.saved)+" ahorrados. Puedes apartar hasta "+cop(Math.min(s.free,item.price-item.saved))+" más.":
      mode==="config"?"Confirma los saldos de Cuadre que puedes usar para compras. La confirmación vale hoy, mientras no cambien los saldos.":"El precio es orientativo y lo puedes ajustar después.";
    $("wish-remove")?.remove();
    if(mode==="edit"){
      $("wish-name").value=item?.name||"";$("wish-price").value=item?cop(item.price):"";$("wish-priority").value=String(item?.priority||2);
      if(item){
        const b=Object.assign(document.createElement("button"),{id:"wish-remove",type:"button",className:"sec",textContent:"Eliminar deseo"});
        b.onclick=()=>{
          const latest=currentItem();
          if(!latest||JSON.stringify(latest)!==original)return failure("El deseo cambió en otro dispositivo. Vuelve a abrirlo.");
          if(!confirm(latest.saved?"¿Eliminar el deseo y liberar su ahorro de "+cop(latest.saved)+"?":"¿Eliminar este deseo?"))return;
          commit({...data(),items:data().items.filter(i=>i.id!==latest.id)},"Deseo eliminado");
        };
        $("wish-edit-fields").append(b);
      }
    }
    if(mode==="config"){
      $("wish-cushion").value=list.cushion?cop(list.cushion):"";
      const accounts=eligible().slice(0,100);
      accountBaseline=signature(accounts);
      $("wish-accounts").innerHTML=accounts.length?accounts.map((a,j)=>'<label class="wish-account"><input type="checkbox" value="'+esc(key(a))+'" '+(list.liquid.includes(key(a))?"checked":"")+'><span>'+esc(walletChoiceLabel(a))+'</span><strong>'+cop(a.balance)+'</strong></label>').join(""):
        '<p class="mute">Todavía no hay saldos. Agrégalos en Cuadre de saldos antes de confirmar.</p>';
    }
    if(mode==="buy"){
      $("wish-actual").value=item.price<=maxPurchase(s,item)?cop(item.price):"";
      const account=$("wish-wallet");
      account.replaceChildren(new Option("Selecciona una cuenta",""),...s.accounts.filter(a=>a.balance>0).map(a=>new Option(walletChoiceLabel(a)+" · "+cop(a.balance),key(a))));
      const category=$("wish-category"), names=Object.keys(S.b.cat).filter(name=>!budgetCategoryArchived(name,s.month)&&!categorySchedule(name,s.month).fixed);
      category.replaceChildren(new Option("Compras de lista secreta",""),...names.filter(n=>n!=="Compras de lista secreta").map(n=>new Option(n,n)));
    }
    formBaseline=formFields();
    refreshDraftStatus();
    $("wishlist-heading").focus({preventScroll:true});
  }
  function commit(list,message,change=null,focusId){
    if(conflict)return failure("Resuelve la sincronización antes de guardar.");
    if(S.wishlist!==undefined&&!M.valid(S.wishlist))return failure("La lista guardada no es válida. Usa tu respaldo para recuperarla primero.");
    if(!M.valid(list))return failure("Revisa los datos del deseo y vuelve a intentar.");
    const previous=S;
    const addedCategory=change?.b?.cat && change.b.cat!==previous.b.cat;
    S={...S,...change,wishlist:list};
    if(!save({requireLocal:true})){S=previous;return failure("No se pudo guardar en este dispositivo. No se registró ningún cambio.");}
    if(addedCategory)buildBud();
    all();showList(focusId);msg(message);
  }
  $("wishlist-form").onsubmit=event=>{
    event.preventDefault();failure("");
    const list=data(), s=finances(list), i=currentItem();
    if(original&&(!i||JSON.stringify(i)!==original))return failure("El deseo cambió. Vuelve a la lista y ábrelo de nuevo.");
    if((mode==="saving"||mode==="buy")&&(!i||!active(i)))return failure("Este deseo ya no está pendiente.");
    const replacing=item=>({...list,items:list.items.map(old=>old.id===item.id?item:old)});
    if(mode==="edit"){
      const name=$("wish-name").value.trim(), price=amount("wish-price"), priority=Number($("wish-priority").value);
      if(!M.nameOk(name)||!M.whole(price,1))return failure("Escribe un nombre y un precio válido en pesos.");
      if(i&&price<i.saved)return failure("Primero libera parte del ahorro si el precio es menor.");
      if(!i&&list.items.length>=M.MAX_ITEMS)return failure("La lista llegó a 100 deseos. Elimina uno para agregar otro.");
      const item={id:i?.id||"w-"+uid().toString(36)+"-"+Math.random().toString(36).slice(2,9),name,price,priority,saved:i?.saved||0};
      return commit(i?replacing(item):{...list,items:[...list.items,item]},"Deseo guardado",null,item.id);
    }
    if(mode==="config"){
      const cushion=amount("wish-cushion",true), accounts=eligible().slice(0,100);
      if(!M.whole(cushion))return failure("Escribe un colchón válido en pesos.");
      if(accountBaseline!==signature(accounts))return failure("Los saldos cambiaron. Vuelve y verifica los valores actualizados.");
      const liquid=[...$("wish-accounts").querySelectorAll("input:checked")].map(el=>el.value);
      return commit(stamp({...list,cushion,liquid},accounts.filter(a=>liquid.includes(key(a))),s.today),liquid.length?"Saldos confirmados para hoy":"Colchón guardado");
    }
    if(mode==="saving"){
      const n=amount("wish-amount"), release=$("wish-direction").value==="release";
      if(!M.whole(n,1))return failure("Escribe un monto positivo en pesos.");
      if(release?n>i.saved:s.gate||n>Math.min(s.free,i.price-i.saved))
        return failure(release?"No puedes liberar más de lo ahorrado.":"La plata libre o el monto que falta para la meta no alcanza.");
      return commit(replacing({...i,saved:i.saved+(release?-n:n)}),release?"Ahorro liberado":"Ahorro apartado",null,i.id);
    }
    if(mode==="buy"){
      const value=amount("wish-actual"), source=$("wish-wallet").value, account=s.accounts.find(a=>key(a)===source);
      if(!M.whole(value,1)||!account)return failure("Indica cuánto pagaste y elige una cuenta confirmada.");
      if(!M.canBuy(s,i,value,account.balance))return failure("Los saldos, pagos o reservas no permiten registrar este importe desde la lista.");
      const chosen=$("wish-category").value;
      let category=chosen||"Compras de lista secreta";
      if(!chosen){
        const base=category;
        for(let suffix=2;budgetCategoryArchived(category,s.month)||categorySchedule(category,s.month).fixed;suffix++)category=base+" "+suffix;
      }
      if(chosen&&(!Object.hasOwn(S.b.cat,chosen)||budgetCategoryArchived(chosen,s.month)||categorySchedule(chosen,s.month).fixed))
        return failure("La categoría cambió. Vuelve a abrir el registro.");
      let id=uid();
      while(S.b.e.some(e=>e.id===id)||S.g.some(e=>e.id===id))id++;
      const expense={id,f:s.today,c:category,v:value,n:i.name,wallet:source,budgetFixed:false,paymentState:"paid",wishId:i.id};
      const wallets=walletAccounts().map(a=>a===account?{...a,balance:a.balance-value}:a);
      const budget={...S.b,cat:Object.hasOwn(S.b.cat,category)?S.b.cat:{...S.b.cat,[category]:0},e:[...S.b.e,expense]};
      return commit(stamp(replacing({...i,saved:0,bought:id}),wallets.filter(a=>list.liquid.includes(key(a))),s.today),
        "Compra registrada como gasto personal",{b:budget,wallets});
    }
  };
  open.onclick=()=>{if(dialog.open)return;dialog.showModal();showList();};
  $("wishlist-close").onclick=()=>{if(confirmDiscard())dialog.close();};
  $("wish-back").onclick=()=>{if(confirmDiscard())showList(selected);};
  dialog.addEventListener("cancel",event=>{if(!confirmDiscard())event.preventDefault();});
  $("wishlist-settings").onclick=()=>showForm("config");
  $("wishlist-add").onclick=()=>showForm("edit");
  $("wishlist-items").onclick=event=>{
    const button=event.target.closest("button[data-wish]");
    if(!button||button.disabled)return;
    const item=data().items.find(i=>i.id===button.dataset.id);
    if(!item)return;
    if(button.dataset.wish==="reopen"){
      if(active(item)||S.b.e.some(e=>e.id===item.bought&&e.wishId===item.id))return;
      const {bought,...again}=item;
      return commit({...data(),items:data().items.map(i=>i.id===item.id?again:i)},"Deseo recuperado",null,item.id);
    }
    if(active(item))showForm(button.dataset.wish,item);
  };
  dialog.addEventListener("close",()=>{
    // Never leave item details or a draft in the sheet after signing out.
    showList();
    $("wishlist-items").replaceChildren();$("wishlist-items")._last=null;
    $("wishlist-breakdown").replaceChildren();$("wish-accounts").replaceChildren();
    $("wish-wallet").replaceChildren();$("wish-category").replaceChildren();
    if($("t-ini").classList.contains("on")&&!document.querySelector("dialog[open]"))open.focus({preventScroll:true});
  });
  $("ruta-wallet-sheet")?.addEventListener("close",refresh);
  window.addEventListener("online",refresh);window.addEventListener("offline",refresh);
  window.MotoWishlist=Object.freeze({refresh});
  refresh();
})();
