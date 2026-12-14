"""Mi Moto 1.21: seven audit findings, isolated synthetic WebKit PWA."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
HOST = "audit-v121.test"


def route(request):
    url = urlsplit(request.request.url)
    asset = root / (url.path.lstrip("/") or "index.html")
    if url.hostname != HOST or asset.parent != root or not asset.is_file():
        return request.abort()
    if asset.name == "supabase.js":
        return request.fulfill(body="window.MotoCloud={currentUser:async()=>null};", content_type="application/javascript")
    return request.fulfill(path=asset)


def seed(page, count):
    page.evaluate("""n=>{
      const f='2026-12-13';
      S.d=[{id:100,f,app:'Didi',ing:180000,com:12000,day:1}];
      S.k={[f]:{km:96,h:5.5}}; S.g=[];
      S.b.cat={Internet:60000,Luz:85000,Agua:40000,"Parqueadero mensual":100000};
      S.b.payDays={Internet:27,Luz:20,Agua:18,"Parqueadero mensual":2};
      S.b.cycles={}; S.b.monthlyDueFrom='2026-12';
      S.b.e=[{id:300,f:'2026-12-11',c:'Luz',v:85000,budgetMonth:'2026-12',budgetFixed:true,paymentState:'paid'},
       ...Array.from({length:n},(_,i)=>({id:201+i,f:'2026-12-'+(27+i),c:'Internet',v:25000,budgetMonth:'2026-12',budgetFixed:true,paymentState:'scheduled',wallet:'efectivo'}))];
      S.b.paidOutside=[]; S.b.occurrenceMarks=[];
      S.vehicleObligations=[
       {id:'a',name:'SOAT',date:'2027-01-03',amount:360000},
       {id:'b',name:'Tecnomecánica',date:'2027-01-26',amount:240000},
       {id:'p',name:'Cuota vencida anterior',date:'2026-11-26',amount:32000},
       {id:'v',name:'Reparación extraordinaria de frenos y ajuste general',date:'2026-12-13',amount:42000},
       {id:'w',name:'PalabraExtremadamenteLargaSinEspaciosDePrueba',date:'2026-12-14',amount:9999999},
       ...Array.from({length:11},(_,i)=>({id:'v'+i,name:'Servicio de prueba '+i,date:'2026-12-'+String(15+i).padStart(2,'0'),amount:35000+i*1000})),
       ...Array.from({length:3},(_,i)=>({id:'l'+i,name:'Cuota vencida '+(i+1),date:'2026-12-0'+(5+i),amount:20000+i*1000}))];
      S.openingBalances={'2026-12':370500};S.wallets=[{name:'Efectivo',balance:210000}];
      buildBud();all();loadDay();
      if(!save({requireLocal:true}))throw new Error('Synthetic fixture not saved');
    }""", count)


with sync_playwright() as p:
    browser = p.webkit.launch()
    for width, theme in ((320,"dark"),(402,"dark"),(430,"light")):
        page = browser.new_page(viewport={"width":width,"height":844}, is_mobile=True, has_touch=True, color_scheme=theme, timezone_id="America/Bogota")
        page.clock.set_fixed_time(datetime(2026,12,13,16,tzinfo=timezone.utc))
        page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        page.route("**/*", route)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto("https://"+HOST)
        expect(page.locator("meta[name=app-version]")).to_have_attribute("content","1.25")
        seed(page,2)
        before = page.evaluate("JSON.stringify([S.b, S.wallets])")
        cash = page.locator("#in")
        expect(cash).to_have_text("$453.000")
        expect(cash).to_have_css("color", "rgb(0, 111, 61)" if theme=="light" else "rgb(41, 189, 112)")
        page.evaluate("document.documentElement.dataset.theme='"+("dark" if theme=="light" else "light")+"'")
        expect(cash).to_have_css("color", "rgb(41, 189, 112)" if theme=="light" else "rgb(0, 111, 61)")
        page.evaluate("delete document.documentElement.dataset.theme")
        home = page.locator("#home-payment-summary")
        expect(home.locator("tbody tr")).to_have_count(4)
        expect(home.locator(".home-due-late")).to_have_count(1)
        assert home.evaluate("""e=>document.documentElement.scrollWidth<=innerWidth+1 &&
          [...e.querySelectorAll('.home-due-concept')].every(cell=>{
            const range=document.createRange();range.selectNodeContents(cell);
            const box=cell.getBoundingClientRect(),money=cell.nextElementSibling.getBoundingClientRect();
            return [...range.getClientRects()].every(r=>r.right<=box.right-3&&r.right<=money.left-3);
          })"""), (width,theme)
        overdue=page.get_by_role("button",name="5 vencidos",exact=True)
        expect(overdue).to_be_visible()
        await_focus=page.locator("#home-overdue-link")
        overdue.tap()
        sheet=page.locator("#ruta-agenda-sheet")
        month=sheet.locator("#agenda-selected-month")
        expect(month).to_have_attribute("data-due-month","2026-11")
        expect(month.get_by_text("Cuota vencida anterior",exact=True)).to_be_visible()
        sheet.get_by_role("button",name="Cerrar próximos pagos").tap()
        expect(await_focus).to_be_focused()
        agenda=page.get_by_role("button",name="Ver agenda",exact=True)
        agenda.tap()
        expect(month).to_have_attribute("data-due-month","2026-11")
        month.get_by_role("button",name="Mes actual",exact=True).tap()
        expect(month).to_have_attribute("data-due-month","2026-12")
        toggle=month.get_by_role("switch",name="Primera semana de enero",exact=True)
        expect(toggle).to_be_focused()
        expect(toggle).not_to_be_checked()
        expect(month.locator("#agenda-preview-summary")).to_have_count(0)
        total=month.locator("tfoot").inner_text()
        toggle.tap()
        expect(toggle).to_be_checked()
        expect(month.locator("#agenda-preview-summary")).to_have_text("1–3 ene · 2 pagos en gris al final")
        expect(month.locator(".agenda-preview-rows time")).to_have_count(2)
        expect(month.locator(".agenda-preview-rows").get_by_role("checkbox")).to_have_count(0)
        assert month.locator("tfoot").inner_text()==total
        assert month.locator(".agenda-payment-label").filter(has_text="Parqueadero").first.evaluate("""e=>{
          const ink=document.createRange(); ink.selectNodeContents(e);
          const lines=[...ink.getClientRects()].filter(r=>r.width>0);
          const first=lines[0];
          return !!first&&lines.every(r=>Math.abs(r.top-first.top)<1);
        }"""), width
        sheet.get_by_role("button",name="enero 2027",exact=True).tap()
        expect(month).to_have_attribute("data-due-month","2027-01")
        expect(sheet.locator(".agenda-cash-heading")).to_have_text("Resumen del mes actual · diciembre 2026")
        expect(sheet.locator(".paid-payments > summary")).to_contain_text("Pagos de diciembre")
        expect(sheet.locator(".paid-payments > summary")).to_contain_text("$85.000")
        expect(toggle).to_have_count(0)
        sheet.get_by_role("button",name="Cerrar próximos pagos").tap()
        agenda.tap()
        expect(month).to_have_attribute("data-due-month","2027-01")
        month.get_by_role("button",name="Mes actual",exact=True).tap()
        expect(toggle).to_be_checked()
        expect(sheet.locator(".agenda-cash-heading")).to_have_count(0)
        assert page.evaluate("JSON.stringify([S.b, S.wallets])")==before

        # 1.24 now shows each programmed movement with its own date/amount
        # plus the recurring residual; clicking resolves that exact record.
        movements=month.locator('input[data-kind="expense-pending"][data-name="Internet"]')
        expect(movements).to_have_count(2)
        assert movements.evaluate_all("items=>items.map(e=>[e.dataset.date,e.dataset.amount])")==[
          ["2026-12-27","25000"],["2026-12-28","25000"]]
        residual=month.locator('input[data-partial="true"][data-name="Internet"]')
        expect(residual).to_have_attribute("data-amount","10000")
        control=month.locator('input[data-kind="expense-pending"][data-id="201"]')
        control.tap()
        expect(sheet).to_be_hidden()
        expect(page.locator('nav [data-t="gas"]')).to_have_attribute("aria-current","page")
        expect(page.locator("#expense-payment-dialog")).to_be_visible()
        expect(page.locator("#expense-payment-detail")).to_contain_text("27 - 12 - 26")
        expect(page.locator("#expense-payment-detail")).to_contain_text("$25.000")
        page.locator("#expense-payment-cancel").tap()
        expect(page.locator("#gfc")).to_have_value("Internet")
        menu=page.locator("#hist .expense-row-menu summary")
        expect(menu).to_have_count(2)
        assert page.evaluate("JSON.stringify([S.b, S.wallets])")==before

        page.locator('nav [data-t="ini"]').tap()
        seed(page,1)
        before=page.evaluate("JSON.stringify([S.b, S.wallets])")
        agenda.tap()
        control.tap()
        expect(sheet).to_be_hidden()
        expect(page.locator("#expense-payment-dialog")).to_be_visible()
        page.locator("#expense-payment-cancel").tap()
        expect(page.locator("#expense-payment-dialog")).to_be_hidden()
        expect(menu.first).to_be_focused()
        menu.first.tap(timeout=3000)
        expect(page.get_by_role("button",name="Marcar pagado",exact=True)).to_be_visible()
        page.keyboard.press("Escape")
        assert page.evaluate("JSON.stringify([S.b, S.wallets])")==before

        # Confirm the sole movement through the original payment dialog:
        # exactly one $25.000 debit and no duplicate Agenda payment mark.
        page.locator('nav [data-t="ini"]').tap()
        agenda.tap()
        control.tap()
        page.locator("#expense-payment-confirm").tap()
        expect(page.locator("#expense-payment-dialog")).to_be_hidden()
        assert page.evaluate("S.wallets[0].balance===185000 && S.b.e.length===2 && S.b.e.find(x=>x.id===201).paymentState==='paid' && !S.b.paidOutside.length")

        page.locator('nav [data-t="ini"]').tap()
        page.evaluate("""()=>{S.vehicleObligations=S.vehicleObligations.filter(o=>o.date>='2026-12-13');
          S.b.cat={"Parqueadero mensual":100000};S.b.payDays={"Parqueadero mensual":2};all()}""")
        expect(page.locator("#home-overdue-link")).to_be_hidden()
        # The January 3 item and January parking have been removed in this fixture:
        # do not show other weeks as part of the first-week preview.
        page.evaluate("""()=>{S.vehicleObligations=S.vehicleObligations.filter(o=>o.id!=='a');S.b.payDays["Parqueadero mensual"]=10;all()}""")
        agenda.tap()
        expect(month.locator("#agenda-preview-summary")).to_contain_text("Sin pagos")
        expect(month.locator(".agenda-preview-rows time")).to_have_count(0)
        assert not errors,errors
        page.close()
        print(f"PASS regresiones 1.21 {width} {theme}: 7 hallazgos, medios de pago intactos",flush=True)
    browser.close()
