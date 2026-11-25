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
  const labeledDates = /(?:\bVENCIMIENTO|\bVIGEN(?:TE|CIA)\s+HASTA|\bFIN\s+DE\s+VIGENCIA|\bVALID[OA]\s+HASTA)\s*[:.-]?\s*(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})\b/g;
  for (const match of normalized.matchAll(labeledDates)) {
    const parts = match[1].split(/[-/.]/);
    const date = pdfDate(parts, parts[0].length === 4);
    if (date) dates.add(date);
  }
  return {plate: plates.size === 1 ? [...plates][0] : "", date: dates.size === 1 ? [...dates][0] : ""};
}

const pdfFile = $("pdf-file");
pdfFile.onchange = async () => {
  const file = pdfFile.files[0], status = $("pdf-status");
  $("pdf-review").hidden = true;
  if (!file) return;
  if (file.size > 12 * 1024 * 1024) {
    status.textContent = "Elige un PDF de hasta 12 MB.";
    return;
  }
  status.textContent = "Leyendo PDF…";
  pdfFile.disabled = true;
  let task;
  try {
    const pdfjs = await import("/pdf.min.mjs");
    pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
    task = pdfjs.getDocument({data:await file.arrayBuffer(), isEvalSupported:false});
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
  if (!savedPlate) S.mo.placa = plate;
  S.doc[$("pdf-kind").value] = date;
  save();
  all();
  pdfFile.value = "";
  $("pdf-review").hidden = true;
  status.textContent = "Vencimiento guardado en Obligaciones vehiculares.";
};
