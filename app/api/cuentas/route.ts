import { env } from "cloudflare:workers";
export const dynamic = "force-dynamic";
function reply(data: unknown, status = 200) {
  return Response.json(data, {status, headers: {"Cache-Control":"private, no-store"}});
}
const vehicleOwner = "7a4acc5e-e892-40f3-ad6a-07dae6b4e026";
function updateVehiclePlan(payload: string) {
  const data = JSON.parse(payload);
  if (data.vehicleTax2026Paid != null || data.clearedAt) return null;
  const plate = String(data.mo?.placa || "").replace(/[\s-]/g, "").toUpperCase();
  if (plate && plate !== "VJL49G") return null;
  if (data.vehiclePlanRevision >= 3 && (data.vehiclePlanYear ?? 2027) !== 2027) return null;
  if (!(data.vehiclePlanRevision >= 3)) {
    data.mo = {...data.mo, placa:"VJL49G", anio:"2024", color:"Azul", km:38000,
      marca:"Suzuki", linea:"Gixxer FI ABS", cilindraje:155, combustible:"Gasolina",
      estado:"Activo", servicio:"Particular", matricula:"2023-11-16",
      organismo:"Secretaría Municipal de Soacha", licencia:"10037728504",
      motor:"BGA1-906323", vin:"9FSED13X9RC109404"};
    data.doc = {...data.doc, SOAT:"2027-01-26", Tecnomecánica:"2027-01-26"};
    delete data.doc.Seguro;
    data.p27 = {...data.p27, soat:370000, tec:240000, seg:0};
    data.vehicleInsurance = {...data.vehicleInsurance, SOAT:"La Previsora · Póliza 3308006291746000",
      Tecnomecánica:"CDA Primero de Mayo · Certificado 187219169"};
    data.vehiclePlan2027 = true;
    data.vehiclePlanYear = 2027;
    data.vehiclePlanRevision = 3;
  }
  data.vehicleTax2026Paid = 170000;
  data.p27 = {...data.p27, imp:180000};
  return JSON.stringify(data);
}
export async function GET(request: Request) {
  const owner = request.headers.get("oai-authenticated-user-id");
  if (!owner) return reply({},401);
  const account = env.DB!.prepare("SELECT version,payload FROM accounts WHERE owner=?").bind(owner);
  let row = await account.first<{version:number,payload:string}>();
  const accountImport = env.ACCOUNT_IMPORT ? JSON.parse(env.ACCOUNT_IMPORT) : null;
  const signedInEmail = request.headers.get("oai-authenticated-user-email")?.toLowerCase();
  const matchesImport = Boolean(signedInEmail && signedInEmail === accountImport?.email?.toLowerCase());
  if (!row && matchesImport) {
    const data = accountImport.data;
    if (data?.s && Array.isArray(data.d) && Array.isArray(data.g)) {
      await env.DB!.prepare("INSERT OR IGNORE INTO accounts(owner,version,payload) VALUES (?,1,?)")
        .bind(owner, JSON.stringify(data)).run();
      row = await account.first<{version:number,payload:string}>();
    }
  }
  if (row && (owner === vehicleOwner || matchesImport)) {
    const updated = updateVehiclePlan(row.payload);
    if (updated) {
      await env.DB!.prepare("UPDATE accounts SET version=version+1,payload=? WHERE owner=? AND version=?")
        .bind(updated,owner,row.version).run();
      row = await account.first<{version:number,payload:string}>();
    }
  }
  return reply(row ? {version:row.version, data:JSON.parse(row.payload)} : {version:0,data:null});
}
export async function PUT(request: Request) {
  const owner = request.headers.get("oai-authenticated-user-id");
  if (!owner) return reply({},401);
  if(request.headers.get("Origin") !== new URL(request.url).origin && new URL(request.headers.get("Origin") || "https://invalid.invalid").host !== request.headers.get("host")) return reply({},403);
  const {version,data} = await request.json();
  if(!Number.isSafeInteger(version)||version<0||!data?.s||!Array.isArray(data.d)||!Array.isArray(data.g)) return reply({},400);
  const body=JSON.stringify(data);
  const result = version === 0
    ? await env.DB!.prepare("INSERT OR IGNORE INTO accounts(owner,version,payload) VALUES (?,1,?)").bind(owner,body).run()
    : await env.DB!.prepare("UPDATE accounts SET version=version+1,payload=? WHERE owner=? AND version=?").bind(body,owner,version).run();
  return result.meta.changes ? reply({version:version+1}) : reply({},409);
}
