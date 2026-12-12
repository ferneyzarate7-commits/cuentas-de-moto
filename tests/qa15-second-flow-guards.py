"""Synthetic Wishlist/reserve/Unicode wallet regressions, never real account data."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="moto-second-guards.test"
def route(r):
    u=urlsplit(r.request.url)
    f=root/(u.path.lstrip("/") or "index.html")
    if u.hostname!=host or not f.is_file() or not f.is_relative_to(root):return r.abort()
    if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    return r.fulfill(path=f)
def nav(p,s):
    p.locator(f'nav [data-t="{s}"]').tap()
def opt(p,id,value):
    p.locator("#"+id).select_option(value)
def click(p,id):
    p.locator("#"+id).tap()
def fill(p,id,text):
    p.locator("#"+id).fill(text)
def val(p,id):
    return p.locator("#"+id).input_value()

with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,scheme in [(320,"dark"),(402,"dark"),(430,"light")]:
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,
                           timezone_id="America/Bogota",color_scheme=scheme)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,11,19,tzinfo=timezone.utc))
        errors=[];prompts=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.route("**/*",route)
        p.goto("https://"+host)
        p.evaluate("""()=>{
           S.d=[]; S.x={}; S.wishlist=MotoWishlistModel.empty();
           S.g=[{id:9,c:'Repuestos',v:50000,f:motoDay(),d:''}];
           S.gc=['Gasolina','Mantenimiento','Repuestos'];
           S.gKinds={'Gasolina':'fuel','Mantenimiento':'maintenance','Repuestos':'other'};
           S.k={[motoDay()]:{km:110,h:5}};
           S.s.galon=16500;S.s.kmgal=110;S.s.mant=130;
           S.wallets=[{name:'Crédito',balance:80000}];
           all();
        }""")
        click(p,"wishlist-open")
        click(p,"wishlist-add")
        assert p.locator("#wishlist-dialog").evaluate("""e=>{
          const box=s=>e.querySelector(s).getBoundingClientRect();
          const a=box('#wish-price'),b=box('#wish-priority'),back=box('#wish-back'),save=box('#wish-save');
          return Math.abs(a.x+a.width+8-b.x)<=1 && Math.abs(a.width-b.width)<=1 &&
            Math.abs(a.y-b.y)<=1 && back.height>=44 && save.height>=44 &&
            Math.abs(back.width-save.width)<=1 && e.scrollWidth<=e.clientWidth+1;
        }""")
        fill(p,"wish-name","Casco");fill(p,"wish-price","300000")
        opt(p,"wish-priority","1")
        expect(p.locator("#wish-draft-status")).to_have_text("Cambios sin guardar")
        def decide(accept):
            def cb(d):
                prompts.append(d.message)
                if accept:d.accept()
                else:d.dismiss()
            p.once("dialog",cb)
        for action in ("wish-back","wishlist-close","escape"):
            decide(False)
            if action=="escape":p.keyboard.press("Escape")
            else:click(p,action)
            expect(p.locator("#wishlist-form")).to_be_visible()
            assert (val(p,"wish-name"),val(p,"wish-price"),val(p,"wish-priority"))==("Casco","300000","1")
        assert len(prompts)==3 and all("cambios sin guardar" in x for x in prompts)
        decide(True);click(p,"wish-back")
        expect(p.locator("#wishlist-list-view")).to_be_visible()
        assert p.evaluate("S.wishlist.items.length")==0
        click(p,"wishlist-settings")
        fill(p,"wish-cushion","1000")
        expect(p.locator("#wish-draft-status")).to_contain_text("sin guardar")
        decide(True)
        p.keyboard.press("Escape")
        expect(p.locator("#wishlist-dialog")).to_be_hidden()
        assert p.evaluate("S.wishlist.cushion")==0
        click(p,"wishlist-open");click(p,"wishlist-add")
        fill(p,"wish-name","Casco")
        fill(p,"wish-price","300000")
        click(p,"wish-save")
        expect(p.locator("#wishlist-items")).to_contain_text("Casco")
        click(p,"wishlist-close")
        # A non-related recent expense must not silently set the category or amount.
        initial=p.evaluate("JSON.stringify([S.g,S.wallets])")
        click(p,"running-cost-open")
        table=p.locator("#home-detail table")
        expect(table).to_contain_text("Estimado")
        expect(table).to_contain_text("Registrado")
        expect(table.locator("tbody tr").first).to_contain_text("$16.500")
        expect(table.locator("tbody tr").nth(1)).to_contain_text("$14.300")
        expect(p.locator("#register-actual-running")).to_be_disabled()
        assert p.locator("#home-detail").evaluate("""e=>{
          const b=s=>e.querySelector(s).getBoundingClientRect();
          return b('.home-detail-header').bottom<b('table').top &&
            b('table').width<=e.clientWidth && e.scrollWidth<=e.clientWidth+1 &&
            b('#reserve-expense-kind').bottom<b('#register-actual-running').top;
        }""")
        opt(p,"reserve-expense-kind","fuel");click(p,"register-actual-running")
        expect(p.locator("#expense-register")).to_be_visible()
        assert (val(p,"gc"),val(p,"gv"),val(p,"expense-wallet"),val(p,"expense-note"))==("Gasolina","","","")
        assert initial==p.evaluate("JSON.stringify([S.g,S.wallets])")
        fill(p,"gv","8700")
        nav(p,"ini");click(p,"running-cost-open")
        opt(p,"reserve-expense-kind","maintenance");click(p,"register-actual-running")
        expect(p.locator("#expense-draft-keep")).to_be_visible()
        click(p,"expense-draft-keep")
        assert (val(p,"gc"),val(p,"gv"))==("Gasolina","$8.700")
        nav(p,"ini");click(p,"running-cost-open")
        opt(p,"reserve-expense-kind","maintenance");click(p,"register-actual-running")
        click(p,"expense-draft-discard")
        assert (val(p,"gc"),val(p,"gv"))==("Mantenimiento","")
        assert initial==p.evaluate("JSON.stringify([S.g,S.wallets])")
        nav(p,"ini");click(p,"wallet-toggle")
        p.locator("#wallet-editor > summary").tap()
        opt(p,"wallet-source","")
        fill(p,"wallet-name","Cre\u0301dito")
        fill(p,"wallet-amount","111000")
        p.locator("#wallet-form button[type=submit],#wallet-form button:not([type])").first.tap()
        expect(p.locator("#wallet-recovery-message")).to_contain_text("Ya existe")
        assert p.evaluate("S.wallets.length===1&&S.wallets[0].balance===80000")
        p.evaluate("""()=>{
          S.wallets.push({name:'Cre\u0301dito',balance:54000});
          S.b.e=[{id:7,c:'Comida',v:10000,f:motoDay(),n:'Legacy',wallet:'cre\u0301dito',paymentState:'paid'}];
          all();
        }""")
        expect(p.locator("#wallet-source option").nth(0)).to_contain_text("cuenta 1")
        expect(p.locator("#wallet-source option").nth(1)).to_contain_text("cuenta 2")
        opt(p,"wallet-source","Cre\u0301dito")
        fill(p,"wallet-amount","55000")
        p.locator("#wallet-form button[type=submit],#wallet-form button:not([type])").first.tap()
        assert p.evaluate("S.wallets[0].balance===80000&&S.wallets[1].balance===55000&&S.b.e[0].wallet==='cre\u0301dito'")
        p.locator("#ruta-wallet-sheet .ruta-sheet-close").tap()
        nav(p,"gas")
        expect(p.locator("#expense-wallet option").nth(1)).to_contain_text("cuenta 1")
        expect(p.locator("#expense-wallet option").nth(2)).to_contain_text("cuenta 2")
        assert val(p,"expense-wallet")==""
        assert not errors, errors
        p.close()
        print(f"PASS: Wishlist draft actions, reserve expense category, Unicode balances ({width} {scheme})")
    browser.close()
