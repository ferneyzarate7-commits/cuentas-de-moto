"""Unsaved form recovery is local, profile scoped, and not a transaction."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="drafts-108.test"
fake_cloud="""window.MotoCloud={
 currentUser:async()=>sessionStorage.getItem('fake-owner')?{id:sessionStorage.getItem('fake-owner')}:null,
 readAccount:async id=>JSON.parse(sessionStorage.getItem('fake-remote-'+id)||'{"version":0,"data":null}'),
 writeAccount:async()=>{window.fakeWrites=(window.fakeWrites||0)+1;return {version:10}},
 signIn:async email=>{const id=email.split('@')[0];sessionStorage.setItem('fake-owner',id);return {id,email}},
 signOut:()=>sessionStorage.removeItem('fake-owner')
};"""
def serve(route):
    request=urlsplit(route.request.url)
    file=root/(request.path.lstrip("/") or "index.html")
    if request.hostname!=host or not file.is_relative_to(root) or not file.is_file():
        return route.abort()
    if file.name=="supabase.js":
        return route.fulfill(body=fake_cloud,content_type="application/javascript")
    if file.name=="index.html" and request.query.startswith("portable="):
        profile=request.query.split("=")[1]
        assert profile in ("copy-a","copy-b")
        return route.fulfill(body=file.read_text().replace('<html lang="es">',f'<html lang="es" data-portable="{profile}">'),
                             content_type="text/html")
    return route.fulfill(path=file)

def tab(page,key):
    page.locator(f"body > nav [data-t={key}]").tap()

def has_draft(page,kind):
    return page.evaluate("(kind)=>localStorage.getItem(cacheKey+'_form-draft-v1_'+kind)!==null",kind)

def view(page,section):
    tab(page,section)
    page.locator(f'#t-{section} [data-work-switch=register]').tap()

def assert_recovered(p,j,e):
    view(p,"reg"); assert p.locator("#i_Didi").input_value().replace("$","").replace(".","")==j.replace("$","").replace(".","")
    view(p,"gas"); expect(p.locator("#expense-note")).to_have_value(e)

def clock(p):
    p.clock.set_fixed_time(datetime(2026,12,12,18,tzinfo=timezone.utc))

with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,theme in [(320,"dark"),(402,"dark"),(430,"light")]:
        p=browser.new_page(viewport={"width":width,"height":874},is_mobile=True,has_touch=True,
                           color_scheme=theme,timezone_id="America/Bogota",service_workers="block")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.route("**/*",serve);clock(p)
        errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto("https://"+host)
        view(p,"reg")
        p.locator("#i_Didi").fill("42000")
        p.locator("#km").fill("65")
        p.locator("#h").fill("4")
        p.locator("#i_Didi").tap()
        p.locator("#bonus-toggle").tap()
        p.locator('[data-bonus-kind="daily"]').tap()
        p.locator("#bonus-amount").fill("8000")
        p.locator("#bonus-included").check()
        view(p,"gas");p.locator("#gv").fill("14000")
        p.locator("#expense-note").fill("Borrador ficticio")
        assert has_draft(p,"journey") and has_draft(p,"expense")
        p.reload()
        assert_recovered(p,"$42.000","Borrador ficticio")
        expect(p.locator("#local-expense-draft")).to_contain_text("recuperado")
        expect(p.locator("#gv")).to_have_value("$14.000")
        assert p.evaluate("S.g.length===0&&S.b.e.length===0&&S.d.length===0")
        view(p,"reg");expect(p.locator("#km")).to_have_value("65")
        expect(p.locator("#h")).to_have_value("4")
        expect(p.locator("[data-bonus-app=Didi]")).to_contain_text("$8.000")
        expect(p.locator("#local-journey-draft")).to_contain_text("recuperado")
        p.evaluate("""()=>{window.originalPut=Storage.prototype.setItem;
           Storage.prototype.setItem=function(k,v){if(k===cacheKey)throw Error('no record');return originalPut.call(this,k,v);};}""")
        p.locator("#addD").tap()
        expect(p.locator("#journey-storage-error")).to_be_visible()
        assert has_draft(p,"journey") and p.evaluate("S.d.length===0")
        p.evaluate("()=>{Storage.prototype.setItem=window.originalPut;}")
        p.locator("#addD").tap()
        assert not has_draft(p,"journey") and p.evaluate("S.d.length===1")
        assert has_draft(p,"expense")
        p.reload()
        assert_recovered(p,"$42.000","Borrador ficticio")
        p.locator("#addG").tap()
        assert not has_draft(p,"expense") and p.evaluate("S.g.length===1")
        p.reload()
        assert_recovered(p,"$42.000","")
        assert p.evaluate("S.g.length===1&&S.d.length===1")
        p.locator("#expense-note").fill("Avisar al cambiar")
        tab(p,"ini");p.locator("#quick-expense").tap()
        expect(p.locator("#expense-draft-prompt")).to_be_visible()
        p.locator("#expense-draft-keep").tap()
        expect(p.locator("#expense-note")).to_have_value("Avisar al cambiar")
        tab(p,"ini");p.locator("#quick-expense").tap();p.locator("#expense-draft-discard").tap()
        assert not has_draft(p,"expense")
        p.evaluate("""()=>{window.originalPut=Storage.prototype.setItem;
           Storage.prototype.setItem=function(k,v){if(k===cacheKey+'_form-draft-v1_expense')throw Error('no draft');return originalPut.call(this,k,v);};}""")
        p.locator("#expense-note").fill("No hay espacio")
        expect(p.locator("#local-expense-draft")).to_contain_text("No se pudo")
        assert not has_draft(p,"expense") and p.evaluate("S.g.length===1")
        p.evaluate("()=>{Storage.prototype.setItem=window.originalPut;}")
        p.locator("#expense-note").fill("Espacio disponible")
        assert has_draft(p,"expense")

        if width==402:
            # Guest and two account identities must never see one another's draft.
            p.evaluate("""()=>{sessionStorage.setItem('fake-owner','owner-a');}""")
            p.reload();p.wait_for_function("cloudUser?.id==='owner-a'&&!busy")
            assert_recovered(p,"","")
            p.locator("#expense-note").fill("Privado de A")
            view(p,"reg");p.locator("#i_Didi").fill("32000")
            p.reload();p.wait_for_function("cloudUser?.id==='owner-a'&&!busy")
            assert_recovered(p,"$32.000","Privado de A")
            assert p.evaluate("!window.fakeWrites&&S.d.length===0&&S.g.length===0")
            # Genuine same-tab identity switches, then reload as restored owner.
            p.evaluate("document.getElementById('cloud-sign-out').click()")
            assert_recovered(p,"$42.000","Espacio disponible")
            p.evaluate("""()=>{$('cloud-email').value='owner-b@test';$('cloud-password').value='fixture';$('cloud-login-button').click();}""")
            p.wait_for_function("cloudUser?.id==='owner-b'&&!busy")
            assert_recovered(p,"","")
            p.evaluate("document.getElementById('cloud-sign-out').click()")
            p.evaluate("""()=>{$('cloud-email').value='owner-a@test';$('cloud-password').value='fixture';$('cloud-login-button').click();}""")
            p.wait_for_function("cloudUser?.id==='owner-a'&&!busy")
            assert_recovered(p,"$32.000","Privado de A")
            # A changed confirmed remote journey remains protected after a cold reload.
            p.evaluate("""()=>{const data=JSON.parse(JSON.stringify(S));data.d=[{id:77,f:'2026-12-12',app:'Didi',ing:21000,com:0,day:1}];
                sessionStorage.setItem('fake-remote-owner-a',JSON.stringify({version:4,data}));}""")
            p.reload();p.wait_for_function("cloudUser?.id==='owner-a'&&revision===4&&!busy")
            view(p,"reg")
            expect(p.locator("#journey-sync-conflict")).to_be_visible()
            assert p.locator("#i_Didi").evaluate("e=>positivePesos(e.value)") == 32000
            p.locator("#addD").tap()
            assert p.evaluate("S.d[0].ing===21000&&!window.fakeWrites")
            p.locator("#journey-use-remote").tap()
            expect(p.locator("#i_Didi")).to_have_value("$21.000")
            assert not has_draft(p,"journey")

            # The restored editor keeps its original account record baseline.
            p.evaluate("""()=>{const data=JSON.parse(JSON.stringify(S));data.g=[{id:120,f:'2026-12-12',c:'Gasolina',v:10000,d:'Original'}];
                sessionStorage.setItem('fake-remote-owner-a',JSON.stringify({version:5,data}));return synchronize();}""")
            p.wait_for_function("revision===5&&!busy")
            p.evaluate("openExpense('moto',S.g[0])")
            expect(p.locator("#expense-draft-prompt")).to_be_visible()
            p.locator("#expense-draft-discard").tap()
            p.locator("#expense-note").fill("Mi edición")
            assert has_draft(p,"expense")
            p.evaluate("""()=>{const data=JSON.parse(JSON.stringify(S));data.g[0].v=11000;
                sessionStorage.setItem('fake-remote-owner-a',JSON.stringify({version:6,data}));}""")
            p.reload();p.wait_for_function("revision===6&&!busy")
            view(p,"gas");expect(p.locator("#expense-sync-conflict")).to_be_visible()
            expect(p.locator("#expense-note")).to_have_value("Mi edición")
            p.locator("#addG").tap()
            assert p.evaluate("S.g[0].v===11000&&!window.fakeWrites")
            p.locator("#expense-sync-review").tap()
            expect(p.locator("#expense-note")).to_have_value("Mi edición")
            assert p.locator("#gv").evaluate("e=>parseExpenseAmount(e.value)") == 11000
            assert has_draft(p,"expense")

            p.goto("https://"+host+"/?portable=copy-a")
            assert_recovered(p,"","")
            p.locator("#expense-note").fill("Solo copia A")
            p.reload();assert_recovered(p,"","Solo copia A")
            p.goto("https://"+host+"/?portable=copy-b")
            assert_recovered(p,"","")
            p.goto("https://"+host+"/?portable=copy-a")
            assert_recovered(p,"","Solo copia A")
        assert not errors,errors
        p.close()
        print(f"PASS {width} {theme}: local draft reload, no record, successful cleanup, rollback and discard.",flush=True)
    browser.close()
