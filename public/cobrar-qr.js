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
  const codes = new Map();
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
  function imageTint(img) {
    const canvas=document.createElement("canvas"), side=36;
    canvas.width=canvas.height=side;
    try {
      const ctx=canvas.getContext("2d",{willReadFrequently:true});
      if(!ctx)return "";
      ctx.drawImage(img,0,0,side,side);
      const pixels=ctx.getImageData(0,0,side,side).data, bins=new Map();
      for(let index=0;index<side*side;index++){
        const at=index*4, r=pixels[at], g=pixels[at+1], b=pixels[at+2];
        const high=Math.max(r,g,b), low=Math.min(r,g,b), chroma=high-low;
        if(pixels[at+3]<200 || high<62 || chroma<36 || chroma/high<.28)continue;
        const x=index%side,y=Math.floor(index/side);
        const rim=Math.min(x,y,side-x-1,side-y-1)<7;
        // Bucket close hues together rather than promoting JPEG edge noise.
        let hue=high===r?(g-b)/chroma:high===g?2+(b-r)/chroma:4+(r-g)/chroma;
        if(hue<0)hue+=6;
        const key=Math.round(hue*3)%18, weight=(rim?2:1)*chroma/high;
        const bin=bins.get(key)||[0,0,0,0];
        bin[0]+=weight;bin[1]+=r*weight;bin[2]+=g*weight;bin[3]+=b*weight;
        bins.set(key,bin);
      }
      const main=[...bins.values()].sort((a,b)=>b[0]-a[0])[0];
      if(!main || main[0]<4)return "";
      return "rgb("+main.slice(1).map(value=>Math.round(value/main[0])).join(", ")+")";
    } catch { return ""; }
    finally { canvas.width=canvas.height=0; }
  }
  image.addEventListener("load",()=>{
    if(!shownBlob || !url || image.getAttribute("src")!==url || !image.naturalWidth ||
       !isCurrent(session,dialogOwner))return;
    const tint=imageTint(image);
    if(tint)dialog.style.setProperty("--cobrar-image-tint",tint);
  });
  function clearImage() {
    if (url) URL.revokeObjectURL(url);
    url = "";
    shownBlob = null;
    image.removeAttribute("src");
    dialog.style.removeProperty("--cobrar-image-tint");
    figure.hidden = true;
  }
  function toggleManage(expanded = false) {
    managePanel.hidden = !expanded;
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
    codes.clear();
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
        ...[...bankNames.keys()].map(async key => [key, await transaction("readonly", store => store.get([owner,key]))])
      ]);
      if (!isCurrent(requestSession,owner)) return;
      for (const [key, data] of loaded) {
        if (data?.bytes instanceof ArrayBuffer && data.bytes.byteLength > 0 &&
            data.bytes.byteLength <= MAX_BYTES && ["image/png", "image/jpeg"].includes(data.type))
          codes.set(key, new Blob([data.bytes], {type:data.type}));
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
    codes.clear();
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
  remove.onclick = async () => {
    const stamp = session, owner = dialogOwner, key = selected, name = bankNames.get(key);
    if (busy || !isCurrent(stamp,owner) || !codes.has(key)) return;
    if (!window.confirm("¿Quitar el QR de " + name + " de este dispositivo?") ||
        !isCurrent(stamp,owner)) return;
    busy = true;
    render();
    try {
      await transaction("readwrite", store => store.delete([owner,key]));
      if (!isCurrent(stamp,owner)) return;
      codes.delete(key);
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
      if (!isCurrent(requestSession,owner)) return;
      await transaction("readwrite", store => store.put({bytes,type:blob.type}, [owner,key]));
      if (isCurrent(requestSession,owner)) {
        codes.set(key, blob);
        toggleManage();
        report("QR guardado.");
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
