"""Runs Lista secreta through the iPhone entry point using only synthetic data."""
import os, sys
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/"public"
host="lista-secreta.test"
TIME=datetime(2026,12,8,16,tzinfo=timezone.utc)
fixture="""()=>{
  Object.assign(S,{d:[],g:[],k:{},x:{},vehicleObligations:[],openingBalances:{'2026-12':720000},
    wallets:[{name:'Nequi',balance:500000},{name:'Efectivo',balance:120000},{name:'Cupo tarjeta',balance:400000}]});
  Object.assign(S.b,{cat:{Internet:50000,Comida:50000},e:[],payDays:{Internet:7},cycles:{},paidOutside:[],occurrenceMarks:[]});
  buildBud();all();resetUndoBaseline();
}"""
auth="window.MotoCloud={currentUser:async()=>null};"
def no_clip(p,sel):
    assert p.locator(sel).evaluate("e=>e.scrollWidth<=e.clientWidth+1"),sel
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
def write(p,field,text):
    p.locator("#"+field).fill(str(text))
def screenshot(p,name):
    if os.getenv("MOTO_WISH_SHOTS") and p.viewport_size["width"]==390 and p.evaluate("matchMedia('(prefers-color-scheme:dark)').matches"):
        p.screenshot(path=Path(os.environ["MOTO_WISH_SHOTS"])/(name+".png"))
def add(p,name,price,priority):
    p.locator("#wishlist-add").tap()
    write(p,"wish-name",name);write(p,"wish-price",price)
    p.locator("#wish-priority").select_option(str(priority))
    p.locator("#wish-save").tap()
    expect(p.locator("#wishlist-items")).to_contain_text(name)
def seed(p):
    p.evaluate(fixture)
    expect(p.locator("#wishlist-caption")).to_contain_text("Pagos")
def go(p):
    p.locator("#wishlist-open").tap()
    expect(p.locator("#wishlist-heading")).to_have_text("Lista secreta")
if __name__=="__main__":
    with sync_playwright() as w:
        engine=os.getenv("MOTO_ENGINE","webkit")
        browser=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
        for width,scheme in [(320,"dark"),(390,"dark"),(430,"dark"),(390,"light")]:
            p=browser.new_page(viewport={"width":width,"height":844},device_scale_factor=2,color_scheme=scheme,is_mobile=True,has_touch=True,timezone_id="America/Bogota")
            p.clock.set_fixed_time(TIME)
            p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
            errors=[];p.on("pageerror",lambda err:errors.append(str(err)))
            def route(r):
                u=urlsplit(r.request.url)
                file=root/(u.path.lstrip("/") or "index.html")
                if u.netloc!=host or not file.is_file() or file.parent!=root:return r.abort()
                if file.name=="supabase.js":return r.fulfill(body=auth,content_type="application/javascript")
                r.fulfill(path=file)
            p.route("**/*",route)
            p.goto("https://"+host)
            p.wait_for_function("typeof window.MotoWishlist !== 'undefined'")
            seed(p)
            before=p.locator("#in").inner_text()
            go(p)
            add(p,"Lavadora",1200000,1);add(p,"Perfume",180000,2);add(p,"Sudadera",135000,3)
            expect(p.locator(".wish-item").first.get_by_role("heading")).to_have_text("Lavadora")
            expect(p.locator(".wish-item").first.locator("[data-wish=buy]")).to_be_disabled()
            expect(p.locator("#wishlist-funds-note")).to_contain_text("Ponte al día")
            p.locator("#wishlist-settings").tap()
            write(p,"wish-cushion","180.000")
            p.locator("#wish-accounts").get_by_text("Nequi",exact=True).click()
            p.locator("#wish-accounts").get_by_text("Efectivo",exact=True).click()
            p.locator("#wish-save").tap()
            expect(p.locator("#wishlist-free")).to_have_text("—")
            assert p.locator("#in").inner_text()==before
            # Records and wallet balances mirror paying both budget categories without exceeding budgets.
            p.evaluate("""()=>{
                S.b.e=[{id:1,c:'Comida',v:50000,f:'2026-12-08',paymentState:'paid'},
                  {id:2,c:'Internet',v:50000,f:'2026-12-08',paymentState:'paid'}];
                all();
            }""")
            expect(p.locator("#wishlist-free")).to_have_text("$440.000")
            p.locator(".wish-item").first.locator("[data-wish=saving]").tap()
            write(p,"wish-amount",140000)
            p.locator("#wish-save").tap()
            expect(p.locator("#wishlist-free")).to_have_text("$300.000")
            expect(p.locator(".wish-item").first).to_contain_text("$140.000 ahorrados")
            expect(p.locator(".wish-ready")).to_have_count(2)
            no_clip(p,"#wishlist-dialog")
            screenshot(p,"lista",)
            assert p.evaluate("S.wallets[0].balance===500000&&S.b.e.length===2&&S.wishlist.items[0].saved===140000")
            p.locator("#wishlist-close").tap()
            expect(p.locator("#wishlist-open")).to_be_focused()
            expect(p.locator("#wishlist-open")).not_to_contain_text("Perfume")
            screenshot(p,"inicio")
            p.reload()
            expect(p.locator("#wishlist-caption")).to_have_text("$300.000 de plata libre")
            go(p)
            item=p.locator(".wish-item").filter(has_text="Perfume")
            item.locator("[data-wish=buy]").tap()
            p.locator("#wish-wallet").select_option("efectivo")
            p.locator("#wish-save").tap()
            expect(p.locator("#wish-error")).to_contain_text("no permiten")
            p.locator("#wish-wallet").select_option("nequi")
            screenshot(p,"compra")
            p.evaluate("""()=>{window.savedQueue=queueSave;queueSave=()=>false;}""")
            p.locator("#wish-save").tap()
            expect(p.locator("#wish-error")).to_contain_text("No se pudo guardar")
            assert p.evaluate("S.b.e.length===2&&S.wallets[0].balance===500000")
            p.evaluate("()=>{queueSave=window.savedQueue;}")
            p.locator("#wish-save").tap()
            expect(p.locator("#wishlist-free")).to_have_text("$120.000")
            expect(p.locator(".wish-ready")).to_have_count(0)
            assert p.evaluate("S.wallets[0].balance===320000&&S.b.e.length===3&&S.b.e[2].n==='Perfume'&&S.wishlist.items[0].saved===140000")
            # A verified balance change cannot silently update the buying allowance.
            p.evaluate("S.wallets[0].balance+=1; renderIni()")
            expect(p.locator("#wishlist-free")).to_have_text("—")
            p.locator("#wishlist-settings").tap();p.locator("#wish-save").tap()
            expect(p.locator("#wishlist-free")).to_have_text("$120.000")
            p.clock.set_fixed_time(datetime(2027,1,1,14,tzinfo=timezone.utc))
            p.evaluate("renderIni()")
            expect(p.locator(".wish-item").first).to_contain_text("$140.000 ahorrados")
            expect(p.locator("#wishlist-free")).to_have_text("—")
            assert not errors,errors
            p.close()
            print(engine,width,scheme,flush=True)
        p=browser.new_page(has_touch=True)
        errors=[];p.on("pageerror",lambda err:errors.append(str(err)))
        p.goto((root/"cuentas-portatil.html").as_uri())
        go(p)
        add(p,"Meta en HTML",100000,2)
        p.reload()
        go(p)
        expect(p.locator(".wish-item")).to_contain_text("Meta en HTML")
        assert not errors,errors
        browser.close()
