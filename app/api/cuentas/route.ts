import { env } from "cloudflare:workers";
export const dynamic = "force-dynamic";
function reply(data: unknown, status = 200) {
  return Response.json(data, {status, headers: {"Cache-Control":"private, no-store"}});
}
export async function GET(request: Request) {
  const owner = request.headers.get("oai-authenticated-user-id");
  if (!owner) return reply({},401);
  const account = env.DB!.prepare("SELECT version,payload FROM accounts WHERE owner=?").bind(owner);
  let row = await account.first<{version:number,payload:string}>();
  if (!row && env.ACCOUNT_IMPORT) {
    const { email, data } = JSON.parse(env.ACCOUNT_IMPORT);
    const signedInEmail = request.headers.get("oai-authenticated-user-email");
    if (signedInEmail && signedInEmail.toLowerCase() === email && data?.s && Array.isArray(data.d) && Array.isArray(data.g)) {
      await env.DB!.prepare("INSERT OR IGNORE INTO accounts(owner,version,payload) VALUES (?,1,?)")
        .bind(owner, JSON.stringify(data)).run();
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
