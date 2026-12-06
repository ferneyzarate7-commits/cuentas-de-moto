"""Isolated regression: python tests/audit-data-browser.py (requires Chromium + Python Playwright)."""
from copy import deepcopy
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright

repo = Path(__file__).resolve().parents[1]
public = repo / "public"
legacy_chromium = repo.parent / "moto-preview" / "chromium"
executable = os.environ.get("AUDIT_CHROMIUM") or (str(legacy_chromium) if legacy_chromium.exists() else None)
site = "https://audit-app-moto.invalid"
fake = """
const key='syntheticLoggedIn';
const user={id:'demo-account',email:'prueba@example.invalid'};
const reply=async (method,payload)=> {
  const res=await fetch('/__synthetic_account',{method,body:payload?JSON.stringify(payload):undefined});
  if(!res.ok) throw new Error('Cuenta ficticia no disponible');
  return res.json();
};
window.MotoCloud={
  currentUser:async()=>localStorage.getItem(key)?user:null,
  signIn:async()=>{localStorage.setItem(key,'yes');return user;},
  signUp:async()=>{localStorage.setItem(key,'yes');return {user};},
  signOut:()=>localStorage.removeItem(key),
  readAccount:async()=>reply('GET'),
  writeAccount:async(_,version,data)=>reply('POST',{version,data})
};
"""
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=executable,args=["--no-sandbox"])
    remote={"version":0,"data":None}
    writes=[]
    mode={"fail":False,"drift_on_write":False}
    def route(r):
        full=r.request.url
        if not full.startswith(site+"/"):
            return r.abort()
        name=full.removeprefix(site+"/").split("?")[0]
        if name=="supabase.js":
            return r.fulfill(content_type="text/javascript",body=fake)
        if name=="__synthetic_account":
            if mode["fail"]:
                return r.fulfill(status=503,body="")
            if r.request.method=="GET":
                return r.fulfill(json=remote)
            payload=json.loads(r.request.post_data)
            if mode["drift_on_write"]:
                mode["drift_on_write"]=False
                remote["version"]+=1
            if payload["version"]!=remote["version"]:
                return r.fulfill(json=None,body="null",content_type="application/json")
            writes.append(deepcopy(payload))
            remote["version"]+=1
            remote["data"]=payload["data"]
            return r.fulfill(json={"version":remote["version"]})
        file=public/(name or "index.html")
        return r.fulfill(path=file) if file.parent==public and file.is_file() else r.fulfill(status=404,body="")
    def new_page():
        p=browser.new_page(viewport={"width":402,"height":874},is_mobile=True,has_touch=True)
        p.route("**/*",route)
        p.on("pageerror",lambda e: print("PAGE ERROR:",e))
        p.goto(site)
        p.wait_for_function("typeof guestSnapshot==='function' && typeof parseExpenseAmount==='function'")
        # synthetic panel confirmation always only in testing
        p.evaluate("window.confirm = () => true")
        return p
    def guest_expense(p,value):
        p.evaluate("showTab('gas'); window.MotoTabs?.select('gas','form')")
        p.locator("#gv").fill(str(value))
        p.locator("#addG").click()
    def sign_in(p, show_profile=False):
        if show_profile:
            p.locator("#settings-menu > summary").click()
            p.locator("[data-settings-route=cuenta]").click()
        p.evaluate("""() => {
          $('cloud-login').hidden=false;
          $('cloud-email').value='prueba@example.invalid';
          $('cloud-password').value='test-password';
          $('cloud-login-button').click();
        }""")
        p.wait_for_function("cloudUser?.id==='demo-account' && !busy")
    def sign_out(p):
        p.evaluate("$('cloud-sign-out').click()")
        p.wait_for_function("cloudUser===null")
    def totals(p): return p.evaluate("S.g.map(x=>x.v)")
    p=new_page()
    guest_expense(p,-34567)
    assert totals(p)==[] and p.locator("#gv").get_attribute("aria-invalid")=="true"
    guest_expense(p,34567)
    assert totals(p)==[34567]
    assert p.locator("#cst").get_attribute("data-sync-state")=="local"
    p.reload()
    assert totals(p)==[34567]
    p.evaluate("window.confirm = () => true")
    print("PASS: rechaza negativos y recupera borrador local tras recargar")

    stale=deepcopy(remote)
    sign_in(p, show_profile=True)
    assert totals(p)==[] and not writes and remote==stale
    profile=p.get_by_role("region",name="Mi perfil",exact=True)
    assert profile.is_visible() and p.locator("#cloud-login-heading").is_hidden()
    assert profile.get_by_text("Administrar perfil",exact=True).is_visible()
    assert [b.inner_text() for b in profile.locator("button:visible").all()]==["Cerrar sesión"]
    assert not profile.locator("#guest-import").count()
    profile.get_by_text("Administrar perfil",exact=True).click()
    assert profile.get_by_label("Nombre del perfil",exact=True).is_visible()
    # Empty account import is explicit and copies, never moves, from Ajustes > Respaldo.
    p.locator("#settings-dialog .d-back").click()
    p.locator(".d-row[data-settings-route=respaldo]").click()
    assert p.evaluate("!guestImportButton.hidden")
    p.get_by_role("button",name="Importar datos de este dispositivo",exact=True).click()
    p.locator("#settings-close").click()
    p.wait_for_function("!busy && revision===1")
    assert totals(p)==[34567] and len(writes)==1 and remote["data"]["g"][0]["v"]==34567
    sign_out(p)
    assert totals(p)==[34567]
    print("PASS: importación explícita solo si cuenta vacía; salir conserva copia local")

    # A different browser with different guest work must not affect an existing account.
    q=new_page()
    guest_expense(q,25000)
    sign_in(q)
    assert totals(q)==[34567] and len(writes)==1
    assert q.evaluate("guestImportButton.hidden && !guestExportButton.hidden")
    sign_out(q)
    assert totals(q)==[25000]
    q.close()
    print("PASS: una cuenta existente no se reemplaza y la copia invitada queda separada")

    # A version conflict is saved locally, survives reload, and requires resolution.
    sign_in(p)
    mode["fail"]=True
    p.context.set_offline(True)
    guest_expense(p,8500)
    assert p.evaluate("dirty && !!JSON.parse(localStorage.getItem(cacheKey)).dirty")
    remote["version"]+=1
    mode["fail"]=False
    p.context.set_offline(False)
    p.evaluate("synchronize()")
    p.wait_for_function("conflict && !busy")
    assert totals(p)==[34567,8500] and len(writes)==1
    p.reload()
    p.wait_for_function("conflict && !busy")
    assert totals(p)==[34567,8500]
    p.evaluate("window.prompt=()=> 'NUBE'; window.confirm=()=>false; resolveButton.click()")
    p.wait_for_function("!busy")
    assert p.evaluate("conflict") and totals(p)==[34567,8500]
    p.evaluate("window.confirm=()=>true; resolveButton.click()")
    p.wait_for_function("!conflict && !busy")
    assert totals(p)==[34567]
    print("PASS: sin conexión y conflicto de versiones conservan la copia pendiente hasta confirmación")
    sign_out(p)

    # Linked maintenance edits are one account change only after duplicate confirmation.
    p.evaluate("""() => {
      const f=iso(new Date());
      S.g=[{id:10,f,c:'Mantenimiento',m:1,v:100000,wallet:'nequi'},
           {id:11,f,c:'Mantenimiento',v:110000,wallet:'nequi'}];
      S.m=[{id:10,f,c:'Aceite',v:100000,km:10000,int:2000}];
      S.wallets=[{name:'Nequi',balance:90000}];
      all(); openExpense('moto',S.g[0]); window.confirm=()=>false;
    }""")
    p.locator("#gv").fill("110000")
    p.locator("#addG").click()
    assert p.evaluate("[S.g[0].v,S.m[0].v,S.wallets[0].balance]")==[100000,100000,90000]
    p.evaluate("window.confirm=()=>true")
    p.locator("#addG").click()
    assert p.evaluate("[S.g.find(x=>x.id===10).v,S.m[0].v,S.wallets[0].balance]")==[110000,110000,80000]
    p.reload()
    assert p.evaluate("[S.g.find(x=>x.id===10).v,S.m[0].v,S.wallets[0].balance]")==[110000,110000,80000]
    print("PASS: cancelar no cambia gasto, mantenimiento ni saldo; confirmar actualiza los tres")
    p.evaluate("""() => {
      S.odo={value:38500,date:iso(new Date()),km:0}; S.mo.km=38500;
      $('reset-scope').value='vehicle'; $('reset-data').click();
      $('reset-word').value='BORRAR'; $('reset-word').dispatchEvent(new Event('input'));
      $('reset-confirm').click();
    }""")
    assert p.evaluate("!S.odo && S.g.length===2 && S.m.length===0")
    p.reload()
    assert p.evaluate("!S.odo && S.g.length===2 && S.m.length===0")
    assert len(writes)==1
    print("PASS: borrar ficha local retira odómetro pero conserva movimientos")
    blocked=new_page()
    blocked.evaluate("""() => {
      const native=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){
        if(k==='cuentasmoto1_cloud') throw new DOMException('Cuota simulada','QuotaExceededError');
        return native.call(this,k,v);
      };
    }""")
    guest_expense(blocked,15000)
    assert blocked.locator('#cst').get_attribute("data-sync-state")=="error"
    assert "Gasto guardado" not in blocked.locator('#msg').inner_text()
    blocked.reload()
    assert totals(blocked)==[]
    blocked.close()
    print("PASS: no anuncia guardado si el navegador rechaza escribir por cuota")

    browser.close()
