"""Payment persistence and read-only paid states, with synthetic iPhone shortcut."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="payment-transaction.test"
with sync_playwright() as pw:
    w=pw.webkit.launch() if os.environ.get("MOTO_ENGINE")=="webkit" else pw.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"))
    for theme,width in (("dark",320),("light",390)):
        p=w.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,
            color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,6,18,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        errors=[]
        p.on("pageerror",lambda error: errors.append(str(error)))
        def route(r):
            u=urlsplit(r.request.url); file=root/(u.path[1:] or "index.html")
            if u.netloc!=host or file.parent!=root or not file.is_file(): return r.abort()
            if file.name=="supabase.js": return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",
                content_type="text/javascript")
            return r.fulfill(path=file)
        p.route("**/*",route)
        p.goto("http://"+host)
        p.evaluate("""()=>{
          S.b.cat={Internet:50000,Arriendo:70000};
          S.b.payDays={Internet:5,Arriendo:12};S.b.cycles={};
          S.b.e=[{id:901,f:'2026-12-05',c:'Arriendo',v:70000}];
          S.b.paidOutside=[];S.b.occurrenceMarks=[];S.wallets=[{name:'Nequi',balance:200000}];
          all(); save({requireLocal:true});
          window.before=()=>JSON.stringify([S.b,S.wallets,calc(['2026-12-01','2026-12-06']).cashMovement,lastSavedSnapshot,undoSnapshot]);
          window.baseline=before();
          window.failure=()=>{const store=Storage.prototype.setItem;window.restore=()=>{Storage.prototype.setItem=store;};
            Storage.prototype.setItem=function(){throw new DOMException('Prueba','QuotaExceededError');};};
          window.failure();
        }""")
        paid=p.locator(".paid-payments")
        current=p.locator(".payment-week-panel").filter(has_text="VENCIDOS")
        p.locator("#ruta-open-agenda").tap()
        expect(current).not_to_have_attribute("open","")
        current.locator(":scope > summary").tap()
        pending=current.locator('input[data-name="Internet"][data-month="2026-12"]')
        overdue=current.locator(".next-payment-entry").filter(has=p.locator('input[data-name="Internet"][data-month="2026-12"]')).locator(".agenda-payment-date.neg")
        expect(overdue).to_contain_text("Vencido")
        if theme=="light":
            assert overdue.evaluate("(e)=>getComputedStyle(e).color")=="rgb(180, 35, 24)"
        expect(paid.locator(":scope > summary")).to_contain_text("$70.000")
        p.once("dialog",lambda d:d.accept()); pending.tap()
        expect(current.get_by_role("alert")).to_contain_text("No se guardó el pago")
        expect(pending).not_to_be_checked()
        expect(paid.locator(":scope > summary")).to_contain_text("$70.000")
        assert p.evaluate("before()===baseline")
        assert p.evaluate("!S.b.paidOutside.length && S.b.e.length === 1")
        p.evaluate("window.restore()")
        p.once("dialog",lambda d:d.accept()); pending.tap()
        expect(paid.locator(":scope > summary")).to_contain_text("$120.000")
        expect(paid.locator(".payment-paid-status",has_text="Pagado")).to_have_count(2)
        action=paid.get_by_role("button",name="Desmarcar pago de Internet")
        expect(action).to_be_visible()
        expect(paid.get_by_role("button",name="Desmarcar pago de Arriendo")).to_have_count(0)
        assert action.evaluate("(e)=>e.getBoundingClientRect().height>=44")
        expect(paid.locator("time",has_text="DOM 06/12")).to_have_count(1)
        assert p.evaluate("S.b.e.filter(e=>e.c==='Internet').length === 1 && S.b.paidOutside.length === 1 && S.wallets[0].balance===200000")
        p.reload()
        p.locator("#ruta-open-agenda").tap()
        expect(paid.locator(":scope > summary")).to_contain_text("$120.000")
        paid.locator(":scope > summary").tap(); paid.locator(".paid-week-group > summary").tap()
        p.evaluate("""()=>{window.originalPut=Storage.prototype.setItem;
           Storage.prototype.setItem=function(){throw new DOMException('Prueba','QuotaExceededError');};}""")
        action.tap(); expect(paid.get_by_role("alert")).to_contain_text("El pago sigue marcado")
        expect(action).to_be_visible()
        assert p.evaluate("S.b.paidOutside.length===1")
        p.evaluate("()=>{Storage.prototype.setItem=window.originalPut;}")
        action.tap()
        expect(paid.locator(":scope > summary")).to_contain_text("$120.000")
        expect(paid.get_by_role("button",name="Desmarcar pago de Internet")).to_have_count(0)
        assert p.evaluate("!S.b.paidOutside.length && S.b.e.length===2 && S.wallets[0].balance===200000")
        p.reload()
        expect(p.locator(".paid-payments > summary")).to_contain_text("$120.000")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        p.close()
    w.close()
    print("Atomic payment + expense, failure rollback on mark/unmark, retry, exactly one record, read-only statuses and no wallet changes.")
