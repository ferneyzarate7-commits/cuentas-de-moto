let recognitionLibrary;
function loadRecognitionLibrary() {
  return recognitionLibrary ||= new Promise((resolve, reject) => {
    const script=document.createElement("script");
    script.src="/ocr/tesseract.min.js";
    script.onload=()=>resolve(window.Tesseract);
    script.onerror=()=>{ recognitionLibrary=null; script.remove(); reject(Error("ocr")); };
    document.head.append(script);
  });
}

function readVehicleDetails(text) {
  const normalized=text.normalize("NFD").replace(/\p{Diacritic}/gu,"").toUpperCase();
  return {
    plate:readVehiclePdf(text).plate,
    year:normalized.match(/\bMODELO\s*[:.-]?\s*((?:19|20)\d{2})\b/)?.[1],
    color:normalized.match(/\bCOLOR\s*[:.-]?[^\S\n]*\n?[^\S\n]*([A-Z]+(?:[ \t]+[A-Z]+)*)/)?.[1]?.trim(),
  };
}

function readTableExpiry(text, kind) {
  const normalized=text.normalize("NFD").replace(/\p{Diacritic}/gu,"").toUpperCase();
  const section=kind==="SOAT"
    ? normalized.match(/POLIZA SOAT([\s\S]*?)(?=REGISTROS POR PAGINA|CERTIFICADO DE REVISION|$)/)?.[1]
    : normalized.match(/CERTIFICADO DE REVISION TECNICO([\s\S]*?)(?=REGISTROS POR PAGINA|$)/)?.[1];
  if (!section) return "";
  const dates=new Set();
  const lines=section.split("\n");
  for (const [index,line] of lines.entries()) {
    const active=kind==="SOAT" ? /\b\d{3}\s+VIGEN/.test(line) : /\bSI\b/.test(line);
    if (!active || /\bNO\b/.test(line) || /\bNO\s*$/.test(lines[index-1] || "")) continue;
    const matches=[...line.matchAll(/(?<!\d)(\d{2})[/-](\d{2})[/-](20\d{2})(?!\d)/g)];
    if (matches.length >= (kind==="SOAT" ? 1 : 2)) {
      const date=pdfDate(matches.at(-1).slice(1),false);
      if (date) dates.add(date);
    }
  }
  return dates.size===1?[...dates][0]:"";
}

async function readScreenshot(input, status, apply) {
  const file=input.files[0];
  if (!file) return;
  if (file.size > 12*1024*1024) {
    status.textContent="Elige una captura de hasta 12 MB.";
    input.value="";
    return;
  }
  const controls=["vehicle-shot","obligation-shot","pdf-file","read-runt","pdf-save"].map($);
  controls.forEach(control=>control.disabled=true);
  status.textContent="Leyendo captura…";
  let worker;
  try {
    const tesseract=await loadRecognitionLibrary();
    worker=await tesseract.createWorker("spa",1,{
      workerPath:"/ocr/worker.min.js",
      corePath:"/ocr/tesseract-core-lstm.wasm.js",
      langPath:"/ocr",
      workerBlobURL:false,
    });
    const {data}=await worker.recognize(file);
    apply(data.text);
  } catch {
    status.textContent="No se pudo leer la captura. Prueba con una imagen PNG o JPG más clara.";
  } finally {
    input.value="";
    controls.forEach(control=>control.disabled=false);
    await worker?.terminate().catch(()=>{});
  }
}

$("vehicle-shot").onchange=event=>readScreenshot(event.target,$("vehicle-shot-status"),text=>{
  $("vehicle-text").value=text.trim();
  const details=readVehicleDetails(text);
  const savedPlate=$("mp").value.trim();
  // OCR often substitutes I for J. A close match can confirm the existing plate.
  const candidate=text.match(/\bPLACA(?:\s+DEL)?\s*[:.-]?\s+([A-Z]{3}\d{2}[A-Z0-9])\b/i)?.[1];
  if (!details.plate && candidate && savedPlate && candidate.toUpperCase().replace(/[IJ]/g,"I")===savedPlate.toUpperCase().replace(/[IJ]/g,"I")) {
    details.plate=savedPlate;
  }
  if (details.plate) $("mp").value=details.plate;
  if (details.year) $("ma").value=details.year;
  if (details.color) $("mc").value=details.color;
  $("vehicle-shot-status").textContent="Revisa la placa, el año y el color en la ficha y toca Guardar ficha.";
  $("mp").focus();
});

$("obligation-shot").onchange=event=>readScreenshot(event.target,$("pdf-status"),text=>{
  $("runt-text").value=text.trim();
  reviewObligationText(text);
  $("pdf-kind").focus();
});
