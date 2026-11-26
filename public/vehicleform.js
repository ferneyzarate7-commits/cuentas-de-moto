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
  const fields = new Map();
  let year;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/^\s*(?:#+|[-*•])?\s*/, "").replace(/\*\*/g, "").trim();
    const heading = line.match(/^Obligaciones vehiculares\s+(20\d{2})\b/i);
    if (heading) year = Number(heading[1]);
    const match = line.match(/^([^—–:]+?)\s*(?:[—–:]|\s-\s)\s*(.+)$/);
    if (match) fields.set(match[1].trim().toLowerCase(), match[2].trim());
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
    const [left, right] = (get(label) || "").split(/\s*[·|]\s*/);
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
  const km = get("Kilometraje actual")?.match(/^[\d.]+/)?.[0];
  if (km) mo.km = Number(km.replace(/\./g, ""));
  const matricula = vehicleFormDate(get("Matrícula inicial") || "");
  if (matricula) mo.matricula = matricula;
  copy("organismo", "Organismo de tránsito");
  copy("licencia", "Licencia de tránsito");
  copy("motor", "Número de motor");
  copy("vin", "VIN y número de chasis");

  const doc = { ...base.doc };
  const p27 = { ...base.p27 };
  const vehicleInsurance = { ...base.vehicleInsurance };
  for (const name of obligations) {
    const label = name === "Seguro" ? "Seguro voluntario" : name;
    const value = get(label)?.replace(/\[[^\]]*\]\(https?:\/\/[^)]+\)|https?:\/\/\S+/g, "").trim();
    const amount = value?.match(/\$\s*(\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?![\d,])/);
    if (!amount) throw Error("Revisa el valor en pesos de " + label + ".");
    const pesos = Number(amount[1].replace(/\./g, ""));
    if (!Number.isSafeInteger(pesos)) throw Error("Revisa el valor en pesos de " + label + ".");
    p27[keys[name]] = pesos;
    const expiry = vehicleFormDate(value);
    if (expiry) doc[name] = expiry;
    else if (/pendiente|por confirmar|no contratado/i.test(value)) delete doc[name];
    const reference = value.split(/\$\s*[\d.]+\.?\s*/)[1]?.trim().replace(/\.$/, "");
    if (reference && /\b(póliza|certificado)\s+(?:n[.°º]\s*)?\d/i.test(reference)) {
      vehicleInsurance[name] = reference;
    }
    if (name === "Seguro" && /no contratado/i.test(value)) delete vehicleInsurance[name];
  }
  return { mo, doc, p27, vehicleInsurance, vehiclePlanYear: year, vehiclePlanRevision: 3 };
}

function applyVehicleForm(replace = false) {
  const status = $("vehicle-form-status");
  const review = $("vehicle-form-review");
  review.hidden = true;
  try {
    const updated = parseVehicleForm($("vehicle-form-text").value, S, OBL, OK);
    const currentPlate = normalizedVehiclePlate(S.mo?.placa);
    const changesPlate = currentPlate && currentPlate !== updated.mo.placa;
    if (changesPlate && !replace) {
      status.textContent = "";
      $("vehicle-form-preview").textContent = [
        "Placa actual: " + currentPlate + " · Placa del formulario: " + updated.mo.placa,
        ...vehicleFormFields(updated.mo).filter(([label, value]) => label !== "Placa" && value)
          .map(([label, value]) => label + ": " + value),
        ...OBL.map(name => name + ": " + cop(updated.p27[OK[name]]) +
          (updated.doc[name] ? " · " + fd(updated.doc[name]) : "")),
      ].join("\n");
      review.hidden = false;
      return;
    }
    if (changesPlate && !S.vehicleDocumentPlate) S.vehicleDocumentPlate = currentPlate;
    Object.assign(S, updated);
    save();
    all();
    $("vehicle-form-text").value = "";
    $("vehicle-prompt-box").hidden = true;
    status.textContent = "Ficha y obligaciones de " + updated.vehiclePlanYear + " actualizadas.";
  } catch (error) {
    status.textContent = error.message;
  }
}

$("apply-vehicle-form").onclick = () => applyVehicleForm();
$("replace-vehicle-form").onclick = () => applyVehicleForm(true);
$("cancel-vehicle-form").onclick = () => {
  $("vehicle-form-review").hidden = true;
  $("vehicle-form-status").textContent = "Vista previa cerrada.";
};
$("vehicle-form-text").addEventListener("input", () => {
  $("vehicle-form-review").hidden = true;
  $("vehicle-form-status").textContent = "";
});
$("vehicle-form-text").addEventListener("paste", event => {
  if (!event.clipboardData) return;
  const text = event.clipboardData.getData("text/plain");
  if (!text) return;
  event.preventDefault();
  $("vehicle-form-text").value = text;
  applyVehicleForm();
});
