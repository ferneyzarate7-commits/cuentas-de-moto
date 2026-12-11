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
  const MAX_BYTES = 4 * 1024 * 1024;
  const codes = new Map();
  let selected = "nequi", url = "", busy = false, pickingBank = null, session = 0, connection;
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
  function clearImage() {
    if (url) URL.revokeObjectURL(url);
    url = "";
    image.removeAttribute("src");
    figure.hidden = true;
  }
  function render() {
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.cobrarBank === selected));
      button.disabled = busy;
    }
    importer.disabled = busy;
    const name = bankNames.get(selected);
    importer.textContent = codes.has(selected) ? "Cambiar QR" : "Agregar QR de " + name;
    importer.setAttribute("aria-label", (codes.has(selected) ? "Cambiar QR de " : "Agregar QR de ") + name);
    clearImage();
    const blob = codes.get(selected);
    if (blob) {
      url = URL.createObjectURL(blob);
      image.src = url;
      image.alt = "Código de cobro de " + name;
      figure.hidden = false;
    }
  }
  function defaultBank() {
    return codes.has("nequi") || !codes.has("bbva") ? "nequi" : "bbva";
  }
  function bankSelected(key) {
    if (!bankNames.has(key) || selected === key) return;
    selected = key;
    report();
    render();
  }
  for (const button of buttons) button.onclick = () => bankSelected(button.dataset.cobrarBank);
  open.onclick = async () => {
    if (dialog.open) return;
    const requestSession = ++session, owner = ownerKey();
    codes.clear();
    selected = defaultBank();
    dialog.showModal();
    report("Cargando QR guardados…");
    busy = true;
    render();
    try {
      if (!owner) throw new Error("Perfil no disponible.");
      const loaded = await Promise.all([...bankNames.keys()].map(async key => [key, await transaction("readonly", store => store.get([owner,key]))]));
      if (requestSession !== session || owner !== ownerKey()) return;
      for (const [key, data] of loaded) {
        if (data?.bytes instanceof ArrayBuffer && data.bytes.byteLength > 0 &&
            data.bytes.byteLength <= MAX_BYTES && ["image/png", "image/jpeg"].includes(data.type))
          codes.set(key, new Blob([data.bytes], {type:data.type}));
      }
      if (selected === "nequi") selected = defaultBank();
      report();
    } catch {
      if (requestSession === session) report("No se pudieron leer los QR guardados en este dispositivo.", true);
    } finally {
      if (requestSession === session) { busy = false; render(); }
    }
  };
  byId("cobrar-close").onclick = () => dialog.close();
  dialog.addEventListener("close", () => {
    ++session;
    busy = false;
    pickingBank = null;
    input.value = "";
    codes.clear();
    clearImage();
  });
  importer.onclick = () => {
    if (busy) return;
    pickingBank = selected;
    input.click();
  };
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
      if (typeof window.jsQR !== "function")
        throw new Error("No se pudo comprobar el QR en este dispositivo. Intenta de nuevo.");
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
          readable = Boolean(window.jsQR(pixels.data, canvas.width, canvas.height, {inversionAttempts:"attemptBoth"}));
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
    const requestSession = session, owner = ownerKey();
    input.value = "";
    pickingBank = null;
    if (!owner || !bankNames.has(key) || !file || busy) return;
    busy = true;
    importer.disabled = true;
    for (const button of buttons) button.disabled = true;
    report("Guardando QR en este dispositivo…");
    let blob;
    try {
      blob = await validatedImage(file);
      if (owner !== ownerKey() || requestSession !== session) return;
      // Storing ArrayBuffer rather than File/Blob avoids WebKit's
      // IndexedDB serialization failures for a selected file.
      const bytes = await blob.arrayBuffer();
      if (owner !== ownerKey() || requestSession !== session) return;
      await transaction("readwrite", store => store.put({bytes,type:blob.type}, [owner,key]));
      if (requestSession === session && owner === ownerKey()) {
        codes.set(key, blob);
        report("QR guardado.");
      }
    } catch (error) {
      if (requestSession === session) report(blob
        ? "No se guardó el QR. La imagen anterior no cambió. Intenta de nuevo."
        : (error.message || "No se pudo abrir la imagen."), true);
    } finally {
      if (requestSession === session) { busy = false; render(); }
    }
  });
})();
