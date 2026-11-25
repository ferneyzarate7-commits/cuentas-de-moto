function pdfDate(parts, yearFirst) {
  const [year, month, day] = (yearFirst ? parts : [parts[2], parts[1], parts[0]]).map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  if (year < 1900 || date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 ||
      date.getUTCDate() !== day) return "";
  return date.toISOString().slice(0, 10);
}

function readVehiclePdf(text) {
  const normalized = text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toUpperCase();
  const plates = new Set([...normalized.matchAll(/\bPLACA\b(?:\s+DEL VEHICULO)?\s*[:.-]?\s*([A-Z]{3})\s*-?\s*(\d{2}[A-Z0-9])\b/g)]
    .map(match => match[1] + match[2]));
  const dates = new Set();
  const labeledDates = /(?:\bVENCIMIENTO|\bVIGEN(?:TE|CIA)\s+HASTA|\bFIN\s+(?:DE\s+)?VIGENCIA|\bFECHA\s+(?:DE\s+)?VENCIM(?:IENTO|\.)|\bFECHA\s+(?:DE\s+)?VIGENCIA|\bVALID[OA]\s+HASTA)\s*[:.-]?\s*(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})\b/g;
  for (const match of normalized.matchAll(labeledDates)) {
    const parts = match[1].split(/[-/.]/);
    const date = pdfDate(parts, parts[0].length === 4);
    if (date) dates.add(date);
  }
  return {plate: plates.size === 1 ? [...plates][0] : "", date: dates.size === 1 ? [...dates][0] : ""};
}

const pdfFile = $("pdf-file");
let reviewedPdf = null;
$("read-runt").onclick = () => {
  const text=$("runt-text").value.trim();
  if (!text || pdfFile.disabled) return;
  reviewObligationText(text);
};
function reviewObligationText(text) {
  const result=readVehiclePdf(text);
  reviewedPdf=null;
  pdfFile.value="";
  $("pdf-plate").value=result.plate || S.mo.placa || "";
  const date=readTableExpiry(text,$("pdf-kind").value) || result.date;
  $("pdf-date").value=date;
  updateDateWeekday($("pdf-date"));
  $("pdf-save").textContent="Guardar vencimiento";
  $("pdf-status").textContent=date ? "Verifica el documento, la placa y el vencimiento." :
    "Confirma el vencimiento en el RUNT y completa la fecha.";
  $("pdf-review").hidden=false;
}

function viewVehiclePdf(kind) {
  try {
    const bytes=Uint8Array.from(atob(S.vehiclePdfs[kind]), character=>character.charCodeAt(0));
    const url=URL.createObjectURL(new Blob([bytes],{type:"application/pdf"}));
    const link=document.createElement("a");
    link.href=url;
    link.target="_blank";
    link.rel="noopener";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  } catch { msg("No se pudo abrir el PDF guardado"); }
}
pdfFile.onchange = async () => {
  const file = pdfFile.files[0], status = $("pdf-status");
  $("pdf-review").hidden = true;
  reviewedPdf = null;
  $("runt-text").value="";
  if (!file) return;
  if (file.size > 512 * 1024) {
    status.textContent = "Elige un PDF de hasta 512 KB.";
    return;
  }
  status.textContent = "Leyendo PDF…";
  pdfFile.disabled = true;
  let task;
  try {
    const pdfjs = await import("/pdf.min.mjs");
    pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
    const bytes=new Uint8Array(await file.arrayBuffer());
    if (new TextDecoder().decode(bytes.subarray(0,5)) !== "%PDF-") throw Error("format");
    const encoded=btoa(bytes.reduce((binary, byte)=>binary+String.fromCharCode(byte),""));
    task = pdfjs.getDocument({data:bytes, isEvalSupported:false});
    const doc = await task.promise;
    if (doc.numPages > 25) throw Error("pages");
    const pages = [];
    for (let i=1; i<=doc.numPages; i++) {
      const content = await (await doc.getPage(i)).getTextContent();
      pages.push(content.items.map(item => item.str || "").join(" "));
    }
    const result = readVehiclePdf(pages.join("\n"));
    $("pdf-plate").value = result.plate;
    $("pdf-date").value = result.date;
    updateDateWeekday($("pdf-date"));
    status.textContent = result.plate && result.date ? "Revisa los datos y el tipo de documento." :
      "Revisa el PDF y completa los campos que quedaron vacíos.";
    reviewedPdf = encoded;
    $("pdf-save").textContent="Guardar vencimiento y PDF";
    $("pdf-review").hidden = false;
  } catch {
    status.textContent = "No se pudo leer el PDF. Usa un archivo sin contraseña de hasta 25 páginas.";
  } finally {
    pdfFile.disabled = false;
    await task?.destroy().catch(() => {});
  }
};

$("pdf-save").onclick = () => {
  const plate = $("pdf-plate").value.toUpperCase().replace(/[\s-]/g,"");
  const savedPlate = (S.mo.placa || "").toUpperCase().replace(/[\s-]/g,"");
  const date = $("pdf-date").value;
  const status = $("pdf-status");
  if (!/^[A-Z]{3}\d{2}[A-Z0-9]$/.test(plate) || !date) {
    status.textContent = "Completa la placa y el vencimiento.";
    return;
  }
  if (savedPlate && plate !== savedPlate) {
    status.textContent = "La placa del PDF debe coincidir con la ficha de tu moto.";
    return;
  }
  if ($("pdf-review").hidden || pdfFile.disabled) return;
  const kind=$("pdf-kind").value;
  if (reviewedPdf && S.vehiclePdfs?.[kind] && !confirm("¿Reemplazar el PDF guardado de "+kind+"?")) return;
  const documents=reviewedPdf ? {...S.vehiclePdfs,[kind]:reviewedPdf} : S.vehiclePdfs;
  const next={...S,vehiclePdfs:documents,doc:{...S.doc,[kind]:date}};
  if (new TextEncoder().encode(JSON.stringify(next)).byteLength>1850000) {
    status.textContent="El respaldo de tu cuenta es demasiado grande para añadir este PDF. Usa un archivo más liviano.";
    return;
  }
  if (!savedPlate) S.mo.placa = plate;
  S.vehiclePdfs=documents;
  S.doc[kind]=date;
  if (!reviewedPdf && $("runt-text").value.trim()) {
    S.vehicleNotes={...S.vehicleNotes,[kind]:$("runt-text").value.trim()};
  }
  const withPdf=Boolean(reviewedPdf);
  reviewedPdf=null;
  save();
  all();
  pdfFile.value = "";
  $("pdf-review").hidden = true;
  $("runt-text").value="";
  status.textContent = withPdf ? "PDF y vencimiento guardados." : "Vencimiento guardado.";
};
