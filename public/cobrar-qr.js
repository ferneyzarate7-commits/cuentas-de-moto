(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const dialog = byId("cobrar-qr"), open = byId("cobrar-open");
  if (!dialog || !open) return;
  if (typeof dialog.showModal !== "function") { open.remove(); return; }
  const buttons = [...dialog.querySelectorAll("[data-cobrar-bank]")];
  const bankNames = new Map([["nequi", "Nequi"], ["bbva", "BBVA"]]);
  const figure = byId("cobrar-figure"), image = byId("cobrar-image");
  const input = byId("cobrar-file"), importer = byId("cobrar-import"), status = byId("cobrar-status");
  const manage = byId("cobrar-manage"), managePanel = byId("cobrar-manage-panel");
  const replace = byId("cobrar-replace"), remove = byId("cobrar-remove");
  const empty = byId("cobrar-empty"), emptyTitle = byId("cobrar-empty-title");
  const MAX_BYTES = 4 * 1024 * 1024;
  const codes = new Map(), templates = new Set(), labels = new Map(), textDrafts=new Map();
  let draftOwner;
  const currentDraft=()=>({holder:holderInput.value,key:keyInput.value});
  async function sameImageBytes(blob,bytes){
    if(!blob||blob.size!==bytes.byteLength)return false;
    const old=new Uint8Array(await blob.arrayBuffer()), next=new Uint8Array(bytes);
    return old.every((value,i)=>value===next[i]);
  }
  const textEditor=byId("cobrar-text-editor"), textForm=byId("cobrar-text-form");
  const holderInput=byId("cobrar-holder-input"), keyInput=byId("cobrar-key-input");
  const artHeading=byId("cobrar-art-heading"), artCaption=byId("cobrar-art-caption");
  const cleanText=(value,max)=>typeof value==="string"?value.replace(/[\u0000-\u001f\u007f]/g," ").trim().slice(0,max):"";
  const renderLabels=()=>{
    const label=labels.get(selected)||{};
    byId("cobrar-art-bank").textContent=bankNames.get(selected);
    byId("cobrar-art-holder").textContent=label.holder||"Escanea para pagar";
    const key=byId("cobrar-art-key");
    key.textContent=label.key?"Llave · "+label.key:"";
    key.hidden=!label.key;
  };
  let selected = "nequi", url = "", shownBlob, busy = false, loading = false;
  let pickingBank, session = 0, connection, decoding, dialogOwner;
  // Match the app's current local profile (guest, account, or portable copy).
  // This key is used only in this origin's IndexedDB, never in uploads.
  const ownerKey = () => typeof K === "string" ? K : null;
  function report(message = "", error = false) {
    status.textContent = message;
    status.dataset.error = String(error);
  }
  function database() {
    if (connection) return connection;
    connection = new Promise((resolve, reject) => {
      const request = indexedDB.open("mimoto-local-receiving-qr", 1);
      request.onupgradeneeded = () => request.result.createObjectStore("codes");
      request.onsuccess = () => {
        const db = request.result;
        db.onversionchange = () => { db.close(); connection = null; };
        resolve(db);
      };
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(new Error("La configuración está abierta en otro lugar."));
    }).catch(error => { connection = null; throw error; });
    return connection;
  }
  async function transaction(mode, perform) {
    const db = await database();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("codes", mode);
      const request = perform(tx.objectStore("codes"));
      tx.oncomplete = () => resolve(request.result);
      tx.onabort = () => reject(tx.error || new Error("No se completó el guardado."));
      tx.onerror = () => reject(tx.error || request.error);
    });
  }
  // Sample only visual colors from the local image. The PNG/JPG, its white
  // quiet zone and its stored bytes remain unchanged, and nothing is sent out.
  const rgb=channels=>"rgb("+channels.map(value=>Math.round(value)).join(", ")+")";
  function imagePalette(img) {
    const canvas=document.createElement("canvas"), side=36;
    canvas.width=canvas.height=side;
    try {
      const ctx=canvas.getContext("2d",{willReadFrequently:true});
      if(!ctx)return null;
      ctx.drawImage(img,0,0,side,side);
      const pixels=ctx.getImageData(0,0,side,side).data, bins=new Map();
      let edgeCount=0, paperCount=0, edgeColor=[0,0,0], darkCount=0, darkColor=[0,0,0];
      for(let index=0;index<side*side;index++){
        const at=index*4, r=pixels[at], g=pixels[at+1], b=pixels[at+2];
        const high=Math.max(r,g,b), low=Math.min(r,g,b), chroma=high-low;
        const x=index%side,y=Math.floor(index/side),dist=Math.min(x,y,side-x-1,side-y-1);
        if(pixels[at+3]<200)continue;
        // The very outside of the artwork is its canvas. Do not choose the
        // screen's base color from the colored ink or the QR's central pixels.
        if(dist<4){
          edgeCount++;
          if(low>=175 && chroma<=45){
            paperCount++;
            [r,g,b].forEach((value,i)=>edgeColor[i]+=value);
          }else if(high<=98){
            darkCount++;
            [r,g,b].forEach((value,i)=>darkColor[i]+=value);
          }
        }
        if(high<62 || chroma<36 || chroma/high<.28)continue;
        const rim=dist<7;
        // Bucket close hues together rather than promoting JPEG edge noise.
        let hue=high===r?(g-b)/chroma:high===g?2+(b-r)/chroma:4+(r-g)/chroma;
        if(hue<0)hue+=6;
        const key=Math.round(hue*3)%18, weight=(rim?2:1)*chroma/high;
        const bin=bins.get(key)||[0,0,0,0];
        bin[0]+=weight;bin[1]+=r*weight;bin[2]+=g*weight;bin[3]+=b*weight;
        bins.set(key,bin);
      }
      const main=[...bins.values()].sort((a,b)=>b[0]-a[0])[0];
      const tint=main && main[0]>=4 ? rgb(main.slice(1).map(value=>value/main[0])) : "";
      const light=edgeCount>=36 && paperCount>=edgeCount*.53;
      const dark=edgeCount>=36 && darkCount>=edgeCount*.53;
      const paper=light?rgb(edgeColor.map(value=>Math.max(231,value/paperCount))):
        dark?rgb(darkColor.map(value=>Math.min(70,value/darkCount))):"";
      return {tint,paper,tone:light?"light":dark?"dark":""};
    } catch { return null; }
    finally { canvas.width=canvas.height=0; }
  }
  image.addEventListener("load",()=>{
    if(!shownBlob || !url || image.getAttribute("src")!==url || !image.naturalWidth ||
       !isCurrent(session,dialogOwner))return;
    if(dialog.dataset.template==="true")return;
    const palette=imagePalette(image);
    if(palette?.tint)dialog.style.setProperty("--cobrar-image-tint",palette.tint);
    if(palette?.paper){
      dialog.style.setProperty("--cobrar-paper",palette.paper);
      dialog.dataset.paper=palette.tone;
    }
  });
  function clearImage() {
    if (url) URL.revokeObjectURL(url);
    url = "";
    shownBlob = null;
    image.removeAttribute("src");
    dialog.style.removeProperty("--cobrar-image-tint");
    dialog.style.removeProperty("--cobrar-paper");
    delete dialog.dataset.paper;
    delete dialog.dataset.template;
    figure.hidden = true;
  }
  function toggleManage(expanded = false) {
    managePanel.hidden = !expanded;
    if(!expanded){
      textEditor.open=false;
      holderInput.value="";
      keyInput.value="";
    }
    manage.setAttribute("aria-expanded", String(expanded));
  }
  function render() {
    const name = bankNames.get(selected), blob = codes.get(selected);
    dialog.dataset.bank=selected;
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.cobrarBank === selected));
      button.disabled = busy;
    }
    for (const control of [importer, manage, replace, remove]) control.disabled = busy;
    empty.hidden = Boolean(blob) || loading;
    manage.hidden = !blob || loading;
    if (manage.hidden) toggleManage();
    emptyTitle.textContent = "QR de " + name;
    importer.setAttribute("aria-label", "Agregar QR de " + name);
    replace.setAttribute("aria-label", "Cambiar QR de " + name);
    remove.setAttribute("aria-label", "Quitar QR de " + name);
    if (blob !== shownBlob) clearImage();
    const template=Boolean(blob)&&templates.has(selected);
    artHeading.hidden=artCaption.hidden=textEditor.hidden=!template;
    byId("cobrar-save-text").disabled=busy;
    if(template){
      dialog.dataset.template="true";
      dialog.dataset.paper="light";
      dialog.style.setProperty("--cobrar-paper","var(--cobrar-template-paper)");
      dialog.style.setProperty("--cobrar-image-tint",selected==="bbva"?"#0758b5":"#135bc0");
      renderLabels();
    }
    if (blob && !shownBlob) {
      shownBlob = blob;
      url = URL.createObjectURL(blob);
      image.src = url;
      image.alt = "Código de cobro de " + name;
      figure.hidden = false;
    }
  }
  function defaultBank(preference) {
    return codes.has(preference) ? preference :
      codes.has("nequi") || !codes.has("bbva") ? "nequi" : "bbva";
  }
  function rememberBank(owner,key) {
    // Preference is local, per profile, and never synchronized with the ledger.
    return transaction("readwrite", store => store.put(key,[owner,"preferred-bank"]));
  }
  const isCurrent = (stamp,owner) => dialog.open && stamp === session &&
    owner === dialogOwner && owner === ownerKey();
  function bankSelected(key) {
    if (!bankNames.has(key) || selected === key || !isCurrent(session,dialogOwner)) return;
    selected = key;
    toggleManage();
    report();
    render();
    if (codes.has(key)) void rememberBank(dialogOwner,key).catch(()=>{});
  }
  for (const button of buttons) button.onclick = () => bankSelected(button.dataset.cobrarBank);
  open.onclick = async () => {
    if (dialog.open) return;
    const requestSession = ++session, owner = ownerKey();
    dialogOwner = owner;
    if(draftOwner!==owner){textDrafts.clear();draftOwner=owner;}
    codes.clear();templates.clear();labels.clear();
    selected = "nequi";
    loading = busy = true;
    toggleManage();
    dialog.showModal();
    report("Cargando QR guardados…");
    render();
    try {
      if (!owner) throw new Error("Perfil no disponible.");
      const [preference,...loaded] = await Promise.all([
        transaction("readonly", store => store.get([owner,"preferred-bank"])).catch(()=>null),
        ...[...bankNames.keys()].map(async key => [key,
          await transaction("readonly", store => store.get([owner,key])),
          await transaction("readonly", store => store.get([owner,key,"labels"])).catch(()=>null)])
      ]);
      if (!isCurrent(requestSession,owner)) return;
      for (const [key, data, label] of loaded) {
        if (data?.bytes instanceof ArrayBuffer && data.bytes.byteLength > 0 &&
            data.bytes.byteLength <= MAX_BYTES && ["image/png", "image/jpeg"].includes(data.type))
          codes.set(key, new Blob([data.bytes], {type:data.type}));
        if(codes.has(key)&&data.template===true)templates.add(key);
        if(codes.has(key)&&label)labels.set(key,{holder:cleanText(label.holder,45),key:cleanText(label.key,50)});
      }
      selected = defaultBank(preference);
      report();
    } catch {
      if (isCurrent(requestSession,owner)) report("No se pudieron leer los QR guardados en este dispositivo.", true);
    } finally {
      if (isCurrent(requestSession,owner)) { loading = busy = false; render(); }
    }
  };
  byId("cobrar-close").onclick = () => dialog.close();
  dialog.addEventListener("close", () => {
    // A previous close event can still be queued if reopened programmatically.
    if (dialog.open) return;
    ++session;
    loading = busy = false;
    dialogOwner = pickingBank = null;
    input.value = "";
    codes.clear();templates.clear();labels.clear();
    toggleManage();
    clearImage();
  });
  function chooseImage() {
    if (busy || !isCurrent(session,dialogOwner)) return;
    pickingBank = selected;
    input.click();
  }
  importer.onclick = replace.onclick = chooseImage;
  manage.onclick = () => toggleManage(managePanel.hidden);
  textEditor.addEventListener("toggle",()=>{
    if(!textEditor.open)return;
    const label=textDrafts.get(selected)||labels.get(selected)||{};
    holderInput.value=label.holder||"";
    keyInput.value=label.key||"";
  });
  textForm.addEventListener("input",()=>{
    if(!isCurrent(session,dialogOwner)||!templates.has(selected)||!textEditor.open)return;
    textDrafts.set(selected,currentDraft());
  });
  textForm.onsubmit=async event=>{
    event.preventDefault();
    const stamp=session, owner=dialogOwner, key=selected;
    if(busy||!isCurrent(stamp,owner)||!templates.has(key))return;
    const label={holder:cleanText(holderInput.value,45),key:cleanText(keyInput.value,50)};
    busy=true;render();
    try {
      await transaction("readwrite",store=>store.put(label,[owner,key,"labels"]));
      if(!isCurrent(stamp,owner))return;
      labels.set(key,label);
      textDrafts.delete(key);
      toggleManage();
      report("Texto guardado en este dispositivo.");
    } catch {
      if(isCurrent(stamp,owner))report("No se guardó el texto. Vuelve a intentar.",true);
    } finally {
      if(isCurrent(stamp,owner)){busy=false;render(); if(managePanel.hidden)manage.focus();}
    }
  };
  remove.onclick = async () => {
    const stamp = session, owner = dialogOwner, key = selected, name = bankNames.get(key);
    if (busy || !isCurrent(stamp,owner) || !codes.has(key)) return;
    if (!window.confirm("¿Quitar el QR de " + name + " de este dispositivo?") ||
        !isCurrent(stamp,owner)) return;
    busy = true;
    render();
    try {
      await transaction("readwrite", store => {
        store.delete([owner,key,"labels"]);
        return store.delete([owner,key]);
      });
      if (!isCurrent(stamp,owner)) return;
      codes.delete(key);templates.delete(key);labels.delete(key);textDrafts.delete(key);
      selected = defaultBank();
      toggleManage();
      report("QR de " + name + " retirado de este dispositivo.");
      if (codes.has(selected)) await rememberBank(owner,selected).catch(()=>{});
    } catch {
      if (isCurrent(stamp,owner)) report("No se pudo quitar el QR. La imagen anterior se conserva.",true);
    } finally {
      if (isCurrent(stamp,owner)) {
        busy = false;
        const focus = managePanel.hidden ? (codes.has(selected) ? manage : importer) : remove;
        render();
        focus.focus();
      }
    }
  };
  function decoder() {
    if (typeof window.jsQR === "function") return Promise.resolve(window.jsQR);
    if (decoding) return decoding;
    decoding = new Promise((resolve,reject)=>{
      const script = document.createElement("script"), data = byId("portable-qr-decoder");
      const fail = () => reject(new Error("No se pudo comprobar el QR. Conéctate e intenta de nuevo."));
      const finish = () => typeof window.jsQR === "function" ? resolve(window.jsQR) : fail();
      if (data) {
        script.textContent = atob(data.textContent);
        document.head.append(script);
        script.remove();
        finish();
      } else {
        script.src = "/jsqr-1.4.0.js";
        script.onload = () => { script.remove(); finish(); };
        script.onerror = () => { script.remove(); fail(); };
        document.head.append(script);
      }
    }).finally(()=>{ decoding = null; });
    return decoding;
  }
  async function validatedImage(file) {
    if (file.size === 0 || file.size > MAX_BYTES) throw new Error("Elige una imagen que pese máximo 4 MB.");
    const data = new Uint8Array(await file.slice(0,8).arrayBuffer());
    const png = [137,80,78,71,13,10,26,10].every((byte,index) => data[index] === byte);
    const jpeg = data[0] === 255 && data[1] === 216 && data[2] === 255;
    if (!png && !jpeg) throw new Error("Usa el QR original en formato PNG o JPG.");
    const blob = file.slice(0, file.size, png ? "image/png" : "image/jpeg");
    const probe = new Image(), temporary = URL.createObjectURL(blob);
    try {
      await new Promise((resolve, reject) => {
        probe.onload = resolve;
        probe.onerror = () => reject(new Error("No se pudo abrir la imagen. Descarga de nuevo el QR original."));
        probe.src = temporary;
      });
      if (probe.naturalWidth < 100 || probe.naturalHeight < 100 || probe.naturalWidth * probe.naturalHeight > 16000000)
        throw new Error("Elige una imagen original entre 100 × 100 píxeles y 16 megapíxeles.");
      const decode = await decoder();
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d", {willReadFrequently:true});
      if (!ctx) throw new Error("No se pudo comprobar el QR en este dispositivo.");
      let readable = false;
      try {
        // Limit work on large phone photos. A second size helps when the QR is small.
        for (const maxEdge of [900, 1800]) {
          const scale = Math.min(1, maxEdge / Math.max(probe.naturalWidth, probe.naturalHeight));
          canvas.width = Math.max(1, Math.round(probe.naturalWidth * scale));
          canvas.height = Math.max(1, Math.round(probe.naturalHeight * scale));
          ctx.fillStyle = "#fff";
          ctx.fillRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(probe, 0, 0, canvas.width, canvas.height);
          const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
          readable = Boolean(decode(pixels.data, canvas.width, canvas.height, {inversionAttempts:"attemptBoth"}));
          if (readable || scale === 1) break;
        }
      } finally {
        canvas.width = canvas.height = 0;
      }
      if (!readable) throw new Error("No encontramos un QR legible. Usa la imagen original. El QR anterior no cambió.");
    } finally {
      URL.revokeObjectURL(temporary);
    }
    return blob;
  }
  input.addEventListener("change", async () => {
    const file = input.files?.[0], key = pickingBank;
    const requestSession = session, owner = dialogOwner;
    input.value = "";
    pickingBank = null;
    if (!isCurrent(requestSession,owner) || !bankNames.has(key) || !file || busy) return;
    busy = true;
    render();
    report("Comprobando QR…");
    let blob;
    try {
      blob = await validatedImage(file);
      if (!isCurrent(requestSession,owner)) return;
      // Storing ArrayBuffer rather than File/Blob avoids WebKit's
      // IndexedDB serialization failures for a selected file.
      const bytes = await blob.arrayBuffer();
      const former=codes.get(key);
      const replaced=Boolean(former)&&!await sameImageBytes(former,bytes);
      if (!isCurrent(requestSession,owner)) return;
      const oldLabel=labels.get(key), oldDraft=textDrafts.get(key);
      const hadText=Boolean(oldLabel?.holder||oldLabel?.key||oldDraft?.holder||oldDraft?.key);
      // The QR and the metadata are committed together. A different
      // image must never inherit an unverified name or key.
      await transaction("readwrite", store => {
        if(replaced)store.delete([owner,key,"labels"]);
        return store.put({bytes,type:blob.type,template:true}, [owner,key]);
      });
      if (isCurrent(requestSession,owner)) {
        codes.set(key, blob);templates.add(key);
        if(replaced){labels.delete(key);textDrafts.delete(key);}
        toggleManage();
        report(replaced&&hadText?"QR cambiado. Revisa el nombre y la llave antes de volver a mostrarlos.":"QR guardado.");
        await rememberBank(owner,key).catch(()=>{});
      }
    } catch (error) {
      if (isCurrent(requestSession,owner)) report(blob
        ? "No se guardó el QR. La imagen anterior no cambió. Intenta de nuevo."
        : (error.message || "No se pudo abrir la imagen."), true);
    } finally {
      if (isCurrent(requestSession,owner)) {
        busy = false;
        render();
        if (!manage.hidden && managePanel.hidden && !dialog.contains(document.activeElement)) manage.focus();
      }
    }
  });
})();
