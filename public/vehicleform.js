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
  const plate = get("Placa")?.replace(/[\s-]/g, "").toUpperCase();
  if (!year || !plate || !/^[A-Z]{3}\d{2}[A-Z0-9]$/.test(plate)) {
    throw Error("Pega el formulario completo con la placa y el año de las obligaciones.");
  }
  const currentPlate = previous.mo?.placa?.replace(/[\s-]/g, "").toUpperCase();
  if (currentPlate && currentPlate !== plate) throw Error("La placa del formulario debe coincidir con la ficha.");

  const mo = { ...previous.mo, placa: plate };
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
  if (typeof mo.cilindraje === "string") mo.cilindraje = Number(mo.cilindraje.match(/^\d+/)?.[0]) || previous.mo?.cilindraje;
  assignPair("Estado y servicio", "estado", "servicio");
  const km = get("Kilometraje actual")?.match(/^[\d.]+/)?.[0];
  if (km) mo.km = Number(km.replace(/\./g, ""));
  const matricula = vehicleFormDate(get("Matrícula inicial") || "");
  if (matricula) mo.matricula = matricula;
  copy("organismo", "Organismo de tránsito");
  copy("licencia", "Licencia de tránsito");
  copy("motor", "Número de motor");
  copy("vin", "VIN y número de chasis");

  const doc = { ...previous.doc };
  const p27 = { ...previous.p27 };
  const vehicleInsurance = { ...previous.vehicleInsurance };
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

function applyVehicleForm() {
  const status = $("vehicle-form-status");
  try {
    const updated = parseVehicleForm($("vehicle-form-text").value, S, OBL, OK);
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

$("apply-vehicle-form").onclick = applyVehicleForm;
$("vehicle-form-text").addEventListener("paste", event => {
  if (!event.clipboardData) return;
  const text = event.clipboardData.getData("text/plain");
  if (!text) return;
  event.preventDefault();
  $("vehicle-form-text").value = text;
  applyVehicleForm();
});
