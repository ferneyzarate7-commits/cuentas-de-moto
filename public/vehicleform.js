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

function vehicleFormDate(value) {
  const match = value.match(/\b(\d{2})\/(\d{2})\/(\d{4})\b/);
  if (!match) return "";
  const [, day, month, year] = match;
  const isoDate = year + "-" + month + "-" + day;
  const date = new Date(isoDate + "T00:00:00Z");
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== isoDate) {
    throw Error("Revisa la fecha " + match[0] + ".");
  }
  return isoDate;
}

function normalizedVehiclePlate(value) {
  return String(value || "").replace(/[\s-]/g, "").toUpperCase();
}

function parseVehicleForm(text, previous, obligations, keys) {
  const fields = new Map(), dueFields = new Map();
  let year;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/^\s*(?:#+|[-*•])?\s*/, "").replace(/\*\*/g, "").trim();
    const heading = line.match(/^Obligaciones vehiculares\s+(20\d{2})\b/i);
    if (heading) { year = Number(heading[1]); continue; }
    const match = line.match(/^([^—–:]+?)\s*(?:[—–:]|\s-\s)\s*(.+)$/);
    if (match) {
      const label = match[1].trim();
      if (year) dueFields.set(label.toLocaleLowerCase("es-CO"), [label,match[2].trim()]);
      else fields.set(label.toLowerCase(), match[2].trim());
    }
  }

  const get = label => {
    const value = fields.get(label.toLowerCase());
    return /^(?:por confirmar|pendiente|sin dato|no disponible)\.?$/i.test(value || "") ? "" : value;
  };
  const plate = normalizedVehiclePlate(get("Placa"));
  if (!year || !plate || !/^[A-Z]{3}\d{2}[A-Z0-9]$/.test(plate)) {
    throw Error("Pega el formulario completo con la placa y el año de las obligaciones.");
  }
  const currentPlate = normalizedVehiclePlate(previous.mo?.placa);
  const replacesVehicle = Boolean(currentPlate && currentPlate !== plate);
  const base = replacesVehicle ? {} : previous;
  const mo = { ...base.mo, placa: plate };
  const copy = (key, label) => {
    const value = get(label);
    if (value) mo[key] = value;
  };
  const assignPair = (label, first, second) => {
    let [left, right] = (get(label) || "").split(/\s*[·|]\s*/);
    // Older templates omitted an empty left slot. Recover the right slot
    // when its shape is unambiguous, without overwriting the saved left one.
    if (right === undefined && left) {
      const rightOnly = label === "Modelo y color" ? !/^\d{4}$/.test(left)
        : label === "Cilindraje y combustible" ? !/^\d/.test(left)
        : /^(particular|público|publico|oficial|diplomático|diplomatico)$/i.test(left);
      if (rightOnly) { right = left; left = ""; }
    }
    if (left) mo[first] = left;
    if (right) mo[second] = right;
  };
  const makeLine = get("Marca y línea");
  if (makeLine) {
    const [make, line] = makeLine.includes("·")
      ? makeLine.split(/\s*·\s*/, 2)
      : (makeLine.match(/^(\S+)\s+(.+)$/)?.slice(1) || [makeLine]);
    mo.marca = make;
    if (line) mo.linea = line;
  }
  assignPair("Modelo y color", "anio", "color");
  assignPair("Cilindraje y combustible", "cilindraje", "combustible");
  if (typeof mo.cilindraje === "string") mo.cilindraje = Number(mo.cilindraje.match(/^\d+/)?.[0]) || base.mo?.cilindraje;
  assignPair("Estado y servicio", "estado", "servicio");
  const km = get("Kilometraje actual");
  const importedKm = km ? parseOdometerReading(km.replace(/\s*km$/i, "")) : null;
  if (km && importedKm === null) throw Error("Revisa el kilometraje actual.");
  if (importedKm !== null) mo.km = importedKm;
  const matricula = vehicleFormDate(get("Matrícula inicial") || "");
  if (matricula) mo.matricula = matricula;
  copy("organismo", "Organismo de tránsito");
  copy("licencia", "Licencia de tránsito");
  copy("motor", "Número de motor");
  copy("vin", "VIN y número de chasis");

  const doc = { ...base.doc };
  const p27 = { ...base.p27 };
  const vehicleInsurance = { ...base.vehicleInsurance };
  const configured = replacesVehicle ? [] : (
    Array.isArray(previous.vehicleObligations) ? previous.vehicleObligations :
    obligations.map(name=>({id:"legacy-"+keys[name],name,
      date:previous.doc?.[name]||"",amount:Number(previous.p27?.[keys[name]]??previous.ob?.[keys[name]])||0}))
      .filter(item=>item.date || item.amount)
  );
  const records = configured.map(item=>({...item}));
  let parsedCount = 0;
  const keyFor = name => name.toLocaleLowerCase("es-CO").replace(/^seguro voluntario$/, "seguro");
  for (const [label,raw] of dueFields.values()) {
    const known=obligations.find(name=>keyFor(name)===keyFor(label));
    const index=records.findIndex(item=>keyFor(item.name)===keyFor(label));
    const value=raw.replace(/\[[^\]]*\]\(https?:\/\/[^)]+\)|https?:\/\/\S+/g,"").trim();
    const amount=value.match(/\$\s*((?:\d{1,3}(?:\.\d{3})+|\d+))(?![\d,]|\.\d)/);
    if (!amount && !known && index<0) continue; // Ignore an extra prose note, not a known obligation.
    if (!amount) throw Error("Revisa el valor en pesos de " + label + ".");
    const pesos=Number(amount[1].replace(/\./g,""));
    if (!Number.isSafeInteger(pesos)) throw Error("Revisa el valor en pesos de " + label + ".");
    const name=known || records[index]?.name || label;
    const existing=records[index];
    const expiry=vehicleFormDate(value);
    const clearDate=/pendiente|por confirmar|no contratado/i.test(value);
    const date=expiry || (!clearDate ? existing?.date || doc[name] || "" : "");
    if (known) {
      p27[keys[name]]=pesos;
      if (date) doc[name]=date;
      else delete doc[name];
    }
    const reference=value.slice(amount.index+amount[0].length).trim().replace(/^\.\s*|\.$/g,"");
    if (reference && /\b(póliza|certificado)\s+(?:n[.°º]\s*)?\d/i.test(reference)) vehicleInsurance[name]=reference;
    if (name==="Seguro" && /no contratado/i.test(value)) delete vehicleInsurance[name];
    if (pesos || date || index>=0) {
      let id=existing?.id || (known?"legacy-"+keys[name]:"vehicle-form-"+year+"-"+parsedCount);
      // An imported extra may not reuse the ID of a previously configured extra.
      if(!existing)while(records.some(item=>item.id===id))id+="-nuevo";
      const entry={...existing,id,name,date,amount:pesos};
      if(index<0)records.push(entry);
      else records[index]=entry;
    }
    parsedCount++;
  }
  if (!parsedCount) throw Error("Incluye al menos una obligación con su valor en pesos.");
  return { mo, doc, p27, vehicleInsurance, vehicleObligations:records,
    vehiclePlanYear:year, vehiclePlanRevision:3, importedKm };
}

let vehicleFormReview = null;
function applyVehicleForm(replace = false) {
  const status = $("vehicle-form-status");
  const review = $("vehicle-form-review");
  review.hidden = true;
  try {
    const text=$("vehicle-form-text").value;
    const updated = parseVehicleForm(text, S, OBL, OK);
    const currentPlate = normalizedVehiclePlate(S.mo?.placa);
    const changesPlate = currentPlate && currentPlate !== updated.mo.placa;
    if (changesPlate && (!replace || vehicleFormReview?.currentPlate!==currentPlate || vehicleFormReview?.text!==text)) {
      vehicleFormReview={currentPlate,text};
      status.textContent = "";
      $("vehicle-form-preview").textContent = [
        "Placa actual: " + currentPlate + " · Placa del formulario: " + updated.mo.placa,
        ...vehicleFormFields(updated.mo).filter(([label, value]) => label !== "Placa" && value)
          .map(([label, value]) => label + ": " + value),
        ...updated.vehicleObligations.map(item => item.name + ": " + cop(item.amount) +
          (item.date ? " · " + fd(item.date) : "")),
      ].join("\n");
      review.hidden = false;
      return;
    }
    const previous = S;
    const {importedKm,...patch}=updated;
    const priorReading=previous.odo?odometerValue():(Number(previous.mo?.km)||0);
    const keepOdometer=!changesPlate && importedKm!==null && priorReading!==null && importedKm<priorReading;
    if (keepOdometer) patch.mo.km=priorReading;
    S={...previous,...patch};
    if (changesPlate && !S.vehicleDocumentPlate) S.vehicleDocumentPlate=currentPlate;
    if (importedKm!==null && !keepOdometer) setOdometer(importedKm);
    else if (changesPlate) delete S.odo;
    if (!save({requireLocal:true})) {
      S=previous;
      if (changesPlate && replace) review.hidden=false;
      status.textContent="No se pudo guardar la ficha. Conservamos el texto para que puedas volver a intentarlo.";
      return;
    }
    all();
    $("vehicle-form-text").value = "";
    $("vehicle-prompt-box").hidden = true;
    vehicleFormReview=null;
    status.textContent = "Ficha y obligaciones de " + updated.vehiclePlanYear + " actualizadas."+
      (keepOdometer?" Conservamos la lectura mayor del odómetro: "+cn(priorReading)+" km.":"");
  } catch (error) {
    status.textContent = error.message;
  }
}

$("apply-vehicle-form").onclick = () => applyVehicleForm();
$("replace-vehicle-form").onclick = () => applyVehicleForm(true);
$("cancel-vehicle-form").onclick = () => {
  vehicleFormReview=null;
  $("vehicle-form-review").hidden = true;
  $("vehicle-form-status").textContent = "Vista previa cerrada.";
};
$("vehicle-form-text").addEventListener("input", () => {
  vehicleFormReview=null;  $("vehicle-form-review").hidden = true;
  $("vehicle-form-status").textContent = "";
});
$("vehicle-form-text").addEventListener("paste", event => {
  if (!event.clipboardData) return;
  const text = event.clipboardData.getData("text/plain");
  if (!text) return;
  event.preventDefault();
  $("vehicle-form-text").value = text;
  $("vehicle-form-text").dispatchEvent(new Event("input",{bubbles:true}));
  $("vehicle-form-status").textContent = "Formulario pegado. Toca Aplicar formulario para revisarlo.";
});
