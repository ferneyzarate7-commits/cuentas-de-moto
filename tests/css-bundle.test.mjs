import assert from "node:assert/strict";
import {mkdtemp,writeFile,readFile,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join,sep} from "node:path";
import {pathToFileURL} from "node:url";
import {bundleMotoCss} from "../scripts/bundle-moto-css.mjs";
const folder=await mkdtemp(join(tmpdir(),"moto-css-"));
const dir=pathToFileURL(folder+sep);
try{
  const html='<head><style>.inline{border:0}</style>\n<link rel="stylesheet" href="/a.css?v=1">\n<link rel="stylesheet" href="/b.css">\n</head>';
  await writeFile(new URL("index.html",dir),html);
  await writeFile(new URL("a.css",dir),".x{color:red}");
  await writeFile(new URL("b.css",dir),".x{color:blue}");
  const name=await bundleMotoCss(dir);
  assert.match(name,/^moto-styles-[\da-f]{12}\.css$/);
  const combined=await readFile(new URL(name,dir),"utf8");
  assert.ok(combined.indexOf("red")<combined.indexOf("blue"));
  assert.match(await readFile(new URL("index.html",dir),"utf8"),new RegExp(name.replace(".","\\.")));
  assert.equal(await bundleMotoCss(dir),null);
  const interrupted=html.replace('\n<link rel="stylesheet" href="/b.css">','<style>.extra{color:green}</style><link rel="stylesheet" href="/b.css">');
  await writeFile(new URL("index.html",dir),interrupted);
  await assert.rejects(bundleMotoCss(dir),/bloque continuo/);
  assert.equal(await readFile(new URL("index.html",dir),"utf8"),interrupted);
}finally{await rm(folder,{recursive:true,force:true});}
