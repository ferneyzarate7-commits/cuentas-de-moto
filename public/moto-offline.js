/* Offline shell only. No account, API, media/QR, backups or actions enter Cache Storage. */
"use strict";
const origin=self.location.origin;
const release=new URL(self.location.href).searchParams.get("v")||"";
const prefix="mimoto-shell:";
const cacheName=prefix+release;
const home=new URL("/",origin).href;
const sourcePattern=/<(?:script\s+src|link\s+rel="stylesheet"\s+href)="(\/[a-z0-9_.-]+\.(?:css|js)(?:\?[a-z0-9_.=&%-]+)?)"/gi;
const cacheable=(response,url)=>response.ok && !response.redirected && response.url===url &&
  !/\b(?:private|no-store)\b/i.test(response.headers.get("cache-control")||"");
async function publicFetch(url){
  return fetch(url,{credentials:"omit",cache:"reload",redirect:"error"});
}
self.addEventListener("install",event=>event.waitUntil((async()=>{
  if(!/^moto-v\d+\.\d+-[a-z0-9-]+$/.test(release))throw Error("Versión de interfaz inválida.");
  const response=await publicFetch(home);
  if(!cacheable(response,home)||!/^text\/html\b/i.test(response.headers.get("content-type")||""))throw Error("Interfaz pública no disponible.");
  const html=await response.clone().text();
  if(!html.includes('<meta name="release" content="'+release+'">')||
      !html.includes('<script id="portable-data" type="application/json">null</script>'))throw Error("Interfaz pública de otra versión.");
  const urls=[...new Set([...html.matchAll(sourcePattern)].map(([,path])=>new URL(path,origin).href))];
  if(urls.length<5||urls.length>50)throw Error("Lista de recursos inválida.");
  const files=await Promise.all(urls.map(async url=>{
    const response=await publicFetch(url);
    const type=response.headers.get("content-type")||"";
    const expected=new URL(url).pathname.endsWith(".css")?/^text\/css\b/i:/(?:java|ecma)script\b/i;
    if(!cacheable(response,url)||!expected.test(type))throw Error("Recurso de interfaz no disponible.");
    return [url,response];
  }));
  const cache=await caches.open(cacheName);
  try{
    await Promise.all(files.map(([url,res])=>cache.put(url,res)));
    // Store the entry last: a partial install cannot claim the shell is ready.
    await cache.put(home,response);
  }catch(error){await caches.delete(cacheName);throw error;}
})()));
self.addEventListener("activate",event=>event.waitUntil((async()=>{
  await Promise.all((await caches.keys()).filter(k=>k.startsWith(prefix)&&k!==cacheName).map(k=>caches.delete(k)));
  await self.clients.claim();
})()));
self.addEventListener("fetch",event=>{
  const request=event.request,url=new URL(request.url);
  if(request.method!=="GET"||url.origin!==origin)return;
  const opening=request.mode==="navigate"&&url.href===home;
  const asset=(request.destination==="script"||request.destination==="style")&&/^\/[a-z0-9_.-]+\.(css|js)$/i.test(url.pathname);
  if(!opening&&!asset)return;
  // Only use the cached shell on network failure, not on a server denial or redirect.
  event.respondWith(fetch(request).catch(async error=>{
    const cached=await (await caches.open(cacheName)).match(request);
    if(cached)return cached;
    throw error;
  }));
});
