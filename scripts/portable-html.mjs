import { readFile, writeFile } from "node:fs/promises";

const publicDir = new URL("../public/", import.meta.url);
const read = (name, encoding) => readFile(new URL(name, publicDir), encoding);
const fileTag = /<script\s+src="\/([a-z0-9_.-]+\.js)(?:\?[^"]*)?"\s*><\/script>/gi;
const styleTag = /<link\s+rel="stylesheet"\s+href="\/([a-z0-9_.-]+\.css)(?:\?[^"]*)?"\s*>/gi;

export async function buildPortable() {
  let html=(await read("index.html","utf8")).replace('<html lang="es">','<html lang="es" data-portable>');
  if (!html.includes('<html lang="es" data-portable>') ||
      !html.includes('<script id="portable-data" type="application/json">null</script>')) {
    throw Error("La versión web no tiene los marcadores necesarios para exportar una copia.");
  }
  const decoderMarker="<!-- portable-qr-decoder -->";
  if (!html.includes(decoderMarker)) throw Error("Falta el lector QR de la copia portátil.");
  const decoder=await read("jsqr-1.4.0.js");
  // Inert bytes until an import is attempted. Local exports should not depend on a server.
  html=html.replace(decoderMarker,()=>'<script type="text/plain" id="portable-qr-decoder">'+decoder.toString("base64")+'</script>');
  for (const [tag,name] of [...html.matchAll(styleTag)]) {
    const css=await read(name,"utf8");
    html=html.replace(tag,()=>'<style>'+css+'</style>');
  }
  for (const [tag,name] of [...html.matchAll(fileTag)]) {
    const js=await read(name,"utf8");
    html=html.replace(tag,()=>'<script>'+js.replace(/<\/script/gi,'<\\/script')+'</script>');
  }
  for (const [tag,name] of [...html.matchAll(/<link[^>]+href="\/(apple-touch-icon\.png|favicon\.svg)"[^>]*>/g)]) {
    const image=await read(name);
    const type=name.endsWith(".png")?"image/png":"image/svg+xml";
    html=html.replace(tag,()=>tag.replace('/'+name,'data:'+type+';base64,'+image.toString('base64')));
  }
  if (/<script[^>]+src="\/|<link[^>]+rel="stylesheet"[^>]+href="\//i.test(html)) {
    throw Error("La copia portátil todavía contiene recursos locales no incorporados.");
  }
  return html;
}

await writeFile(new URL("cuentas-portatil.html", publicDir), await buildPortable());
