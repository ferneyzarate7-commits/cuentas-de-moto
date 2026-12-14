"""The monthly agenda includes one-off scheduled cash without charging it."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
HOST = "audit-v122-agenda.test"

def route(request):
    url = urlsplit(request.request.url)
    asset = root / (url.path.lstrip("/") or "index.html")
    if url.hostname != HOST or asset.parent != root or not asset.is_file():
        return request.abort()
    if asset.name == "supabase.js":
        return request.fulfill(body="window.MotoCloud={currentUser:async()=>null};", content_type="application/javascript")
    return request.fulfill(path=asset)

with sync_playwright() as p:
    browser=p.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(430,"light")):
        page=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,
            timezone_id="America/Bogota",color_scheme=theme)
        page.set_default_timeout(15000)
        page.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc))
        page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        page.route("**/*",route)
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto("https://"+HOST)
        page.evaluate("""()=>{
          S.g=[{id:401,f:"2026-12-18",c:"Mantenimiento",v:65000,d:"Cambio de frenos agendado",paymentState:"scheduled",wallet:"efectivo"},
               {id:403,f:"2027-01-02",c:"Mantenimiento",v:35000,d:"Ajuste de enero",paymentState:"scheduled"}];
          S.b.cat={Comida:200000};S.b.payDays={};S.b.cycles={};S.b.paidOutside=[];S.b.occurrenceMarks=[];
          S.b.e=[{id:402,f:"2026-12-19",c:"Comida",v:45000,n:"Almuerzo agendado",paymentState:"scheduled",budgetFixed:false,budgetMonth:"2026-12"}];
          S.vehicleObligations=[]; S.wallets=[{name:"Efectivo",balance:100000}];
          all();save({requireLocal:true});
        }""")
        state="JSON.stringify([S.g,S.b.e,S.wallets])"
        baseline=page.evaluate(state)
        page.locator("#ruta-open-agenda").evaluate("e=>e.click()")
        sheet=page.locator("#ruta-agenda-sheet")
        expect(sheet.locator("tfoot")).to_contain_text("$110.000")
        expect(sheet.get_by_text("Cambio de frenos agendado",exact=True)).to_have_count(1)
        expect(sheet.get_by_text("Almuerzo agendado",exact=True)).to_have_count(1)
        sheet.get_by_role("switch").click()
        expect(sheet.locator(".agenda-preview-rows")).to_contain_text("Ajuste de enero")
        expect(sheet.locator(".agenda-preview-rows").get_by_role("checkbox")).to_have_count(0)
        expect(sheet.locator("tfoot")).to_contain_text("$110.000")
        assert page.evaluate(state)==baseline
        sheet.get_by_role("checkbox",name="Marcar como pagado: Cambio de frenos agendado").click()
        expect(sheet).to_be_hidden()
        expect(page.locator("#expense-payment-dialog")).to_be_visible()
        expect(page.locator("#gft")).to_have_value("moto")
        page.locator("#expense-payment-cancel").click()
        assert page.evaluate(state)==baseline
        page.locator('nav [data-t="ini"]').click()
        page.locator("#ruta-open-agenda").evaluate("e=>e.click()")
        sheet.get_by_role("checkbox",name="Marcar como pagado: Cambio de frenos agendado").click()
        page.locator("#expense-payment-confirm").click()
        expect(page.locator("#expense-payment-dialog")).to_be_hidden()
        assert page.evaluate("[S.g.find(x=>x.id===401).f,S.g.find(x=>x.id===401).paymentState,S.wallets[0].balance,S.g.length]")==["2026-12-14","paid",35000,2]
        page.locator('nav [data-t="ini"]').click()
        page.locator("#ruta-open-agenda").evaluate("e=>e.click()")
        expect(sheet.locator("tfoot")).to_contain_text("$45.000")
        sheet.get_by_role("checkbox",name="Marcar como pagado: Almuerzo agendado").click()
        expect(page.locator("#gft")).to_have_value("personal")
        expect(page.locator("#expense-payment-dialog")).to_be_visible()
        page.locator("#expense-payment-cancel").click()
        page.locator('nav [data-t="ini"]').click()
        page.evaluate("""()=>{
          S.b.cat.Internet=60000;S.b.payDays.Internet=24;S.b.monthlyDueFrom="2026-12";
          S.b.e.push({id:404,f:"2026-12-24",c:"Internet",v:60000,budgetMonth:"2026-12",budgetFixed:true,paymentState:"scheduled"});
          all();
        }""")
        page.locator("#ruta-open-agenda").evaluate("e=>e.click()")
        expect(sheet.get_by_role("checkbox",name="Marcar como pagado: Internet")).to_have_count(1)
        expect(sheet.locator("tfoot")).to_contain_text("$105.000")
        assert not errors,errors
        print("PASS",width,theme,"programados, deduplicación, vista previa y pago puntual")
        page.close()
