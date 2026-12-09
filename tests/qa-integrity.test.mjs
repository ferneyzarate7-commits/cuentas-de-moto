import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import fs from "node:fs";
const text=fs.readFileSync(new URL("../public/supabase.js",import.meta.url),"utf8");
const state={access_token:"old",refresh_token:"old-refresh",expires_at:1,user:{id:"a"}};
const sessionKey="moto_supabase_session";
const good={access_token:"new",refresh_token:"new-refresh",expires_at:Math.floor(Date.now()/1000)+3600,user:{id:"a"}};
function fixture(respond){
  const storage=new Map([[sessionKey,JSON.stringify(state)]]);
  const calls=[];
  const world={window:{},location:{hash:""},URLSearchParams,
    localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},
    fetch:async (url,options)=>{calls.push(url);return respond(url,options);}};
  vm.runInNewContext(text,world);
  return {app:world.window.MotoCloud,storage,calls};
}
const response=(status,body)=>({ok:status>=200&&status<300,status,json:async()=>body});
test("503 retains the account and refuses cloud writes until a refresh succeeds",async()=>{
  let online=false;
  const {app,storage,calls}=fixture(u=>u.includes("grant_type")?
    online?response(200,good):response(503,{message:"indisponible"}):
    response(200,[{version:9,payload:{marker:"example"}}]));
  assert.equal((await app.currentUser()).id,"a");
  assert.equal(JSON.parse(storage.get(sessionKey)).access_token,"old");
  await assert.rejects(app.writeAccount("a",8,{}));
  assert.ok(calls.every(u=>u.includes("grant_type")));
  online=true;
  assert.equal((await app.readAccount("a")).version,9);
  assert.equal(JSON.parse(storage.get(sessionKey)).access_token,"new");
});
test("concurrent refresh requests share one renewal",async()=>{
  let release;
  const {app,calls}=fixture(u=>u.includes("grant_type")?new Promise(r=>{release=r}):response(200,[]));
  const a=app.currentUser(),b=app.readAccount("a");
  await Promise.resolve();await Promise.resolve();
  assert.equal(calls.length,1);
  release(response(200,good));
  assert.equal((await a).id,"a");
  assert.equal((await b).version,0);
});
test("a definitive expired refresh clears the old session",async()=>{
  const {app,storage}=fixture(()=>response(400,{error_code:"refresh_token_not_found"}));
  assert.equal(await app.currentUser(),null);
  assert.ok(!storage.has(sessionKey));
});
test("an in-flight refresh cannot undo a logout",async()=>{
  let release;
  const {app,storage}=fixture(()=>new Promise(r=>{release=r}));
  const pending=app.currentUser();
  await Promise.resolve();
  app.signOut();
  release(response(200,good));
  assert.equal(await pending,null);
  assert.ok(!storage.has(sessionKey));
});
