import { readFile, writeFile } from "node:fs/promises";

const publicDir = new URL("../public/", import.meta.url);
const read = name => readFile(new URL(name, publicDir), "utf8");
let html = (await read("cuentas.html")).replace('<html lang="es">', '<html lang="es" data-portable>');
const css = await read("ruta.css");
html = html.replace('<link rel="stylesheet" href="/ruta.css">', () => '<style>' + css + '</style>');
for (const match of html.matchAll(/<script src="\/(\w+\.js)"><\/script>/g)) {
  const script = await read(match[1]);
  html = html.replace(match[0], () => '<script>' + script.replace(/<\/script/gi, '<\\/script') + '</script>');
}
await writeFile(new URL("cuentas-portatil.html", publicDir), html);
