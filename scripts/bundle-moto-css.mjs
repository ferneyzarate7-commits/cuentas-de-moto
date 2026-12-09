// Production-only build step: preserve exact cascade order, with one hashed CSS request.
// Portable files are assembled from the original source before this step.
import {readFile,writeFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";
export async function bundleMotoCss(publicDir=new URL("../public/",import.meta.url)) {
  const index=new URL("index.html",publicDir);
  let html=await readFile(index,"utf8");
  const pattern=/<link\s+rel="stylesheet"\s+href="\/([a-z0-9_.-]+\.css)(?:\?[^"]*)?"\s*>/gi;
  const tags=[...html.matchAll(pattern)];
  if(tags.length<=1)return null;
  const start=tags[0].index;
  const end=tags.at(-1).index+tags.at(-1)[0].length;
  if(html.slice(start,end).replace(pattern,"").trim())throw Error("Las hojas de estilo no forman un bloque continuo; no se alteró la cascada.");
  const parts=await Promise.all(tags.map(async ([,file])=>{
    const css=await readFile(new URL(file,publicDir),"utf8");
    if(/^\s*@(?:charset|import)\b/im.test(css))throw Error("CSS requiere tratamiento individual: "+file);
    return "/* "+file+" */\n"+css;
  }));
  const content=parts.join("\n\n"), digest=createHash("sha256").update(content).digest("hex").slice(0,12);
  const name="moto-styles-"+digest+".css";
  await writeFile(new URL(name,publicDir),content);
  html=html.slice(0,start)+'<link rel="stylesheet" href="/'+name+'">'+html.slice(end);
  await writeFile(index,html);
  console.log("Mi Moto: "+parts.length+" hojas de estilo → "+name);
  return name;
}
if(process.argv[1]&&new URL(import.meta.url).href===pathToFileURL(process.argv[1]).href)await bundleMotoCss();
