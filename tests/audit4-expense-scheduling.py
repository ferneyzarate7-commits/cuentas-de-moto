"""Safari-sized exercise of scheduled, legacy, confirmed expenses and transcription."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]/"public"
HOST="expense-audit-four.test"

def route(request):
    url=urlsplit(request.request.url)
    path=ROOT/(url.path[1:] or "index.html")
    if url.netloc==HOST and path.parent==ROOT and path.is_file():
        request.fulfill(path=path)
    else:
        request.abort()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    for width in (320,390,430):
        page=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,
                              timezone_id="America/Bogota",color_scheme="dark" if width==390 else "light")
        page.clock.set_fixed_time(datetime(2026,12,29,16,tzinfo=timezone.utc))
        errors=[]
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*",route)
        page.goto("http://"+HOST)
        page.evaluate("""()=>{
          S.openingBalances={'2026-12':100000};
          S.wallets=[{name:'Nequi',balance:100000}];
          S.b.cat={'Arriendo':80000};
          S.b.payDays={'Arriendo':4};
          all();save();
        }""")
        page.locator('nav [data-t=gas]').click()
        page.locator('#t-gas [data-work-switch=register]').click()
        page.locator("#gt").select_option("personal")
        page.locator("#gf").fill("2027-01-04")
        page.locator("#gc").select_option("Arriendo")
        page.locator("#gv").fill("25000")
        page.locator("#expense-wallet").select_option("nequi")
        page.locator("#expense-note").fill("Por confirmar")
        expect(page.locator("#addG")).to_have_text("Programar gasto")
        expect(page.locator("#expense-payment-hint")).to_contain_text("No se descuenta")
        page.locator("#addG").click()
        assert page.evaluate("[S.wallets[0].balance,S.b.e[0].paymentState,calc(['2026-12-01','2027-01-31']).personal]")==[100000,"scheduled",0]
        page.reload()
        assert page.evaluate("[S.wallets[0].balance,S.b.e[0].paymentState]")==[100000,"scheduled"]
        page.clock.set_fixed_time(datetime(2027,1,6,16,tzinfo=timezone.utc))
        page.evaluate("all()")
        assert page.evaluate("[S.wallets[0].balance,calc(['2027-01-01','2027-01-31']).personal]")==[100000,0]
        assert page.evaluate("buildMovementRows('2027-01').some(r=>r[1]==='Programado'&&r[4]==='Por confirmar')")
        page.evaluate("""()=>{
          showTab("gas"); window.MotoTabs?.select("gas","history");
          $("gft").value="personal"; $("gfm").value="2027-01"; renderHist();
          $("hist").querySelector("[data-a=e]").click();
        }""")
        page.locator("#gf").fill("2027-01-05")
        page.locator("#addG").click()
        assert page.evaluate("[S.b.e[0].f,S.b.e[0].paymentState,S.wallets[0].balance]")==["2027-01-05","scheduled",100000]
        page.locator('nav [data-t=ini]').click()
        dialog=page.locator("#expense-payment-dialog")
        page.locator('#next-payment [data-payment-check][data-name=Arriendo][data-month="2027-01"]').evaluate(
            '(checkbox)=>{checkbox.checked=true;checkbox.dispatchEvent(new Event("change",{bubbles:true}))}')
        expect(dialog).to_be_visible()
        assert page.evaluate("[S.b.e.length,S.wallets[0].balance]")==[1,100000]
        assert dialog.bounding_box()["width"]<=width
        expect(dialog).to_contain_text("Se descontará una sola vez de Nequi")
        dialog.locator("#expense-payment-date").fill("2027-01-07")
        dialog.locator("#expense-payment-confirm").click()
        expect(dialog.locator("#expense-payment-error")).to_contain_text("no puede ser futura")
        dialog.locator("#expense-payment-date").fill("2026-12-30")
        page.evaluate("""()=>{window.realStorageSet=Storage.prototype.setItem;
          Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};}""")
        dialog.locator("#expense-payment-confirm").click()
        expect(dialog.locator("#expense-payment-error")).to_contain_text("No se descontó dinero")
        assert page.evaluate("[S.wallets[0].balance,S.b.e[0].paymentState]")==[100000,"scheduled"]
        page.evaluate("()=>{Storage.prototype.setItem=window.realStorageSet}")
        dialog.locator("#expense-payment-confirm").click()
        expect(dialog).to_be_hidden()
        assert page.evaluate("""()=>{const e=S.b.e[0];return [
          S.wallets[0].balance,e.paymentState,e.f,e.scheduledFor,expenseBudgetMonth(e),
          calc(['2026-12-01','2026-12-31']).personal,calc(['2027-01-01','2027-01-31']).personal,
          budgetPaymentRemaining('Arriendo','2027-01','2027-01-06')];}""")==[75000,"paid","2026-12-30","2027-01-05","2027-01",25000,0,55000]
        assert page.locator('#hist .expense-row-buttons [data-a=p]').count()==0
        page.reload()
        assert page.evaluate("[S.wallets[0].balance,S.b.e[0].paymentState]")==[75000,"paid"]

        page.evaluate("""()=>{
          S.g=[{id:410,f:"2027-01-10",c:"Gasolina",d:"Legado",v:5000,wallet:"nequi"},
               {id:411,f:"2027-01-10",c:"Gasolina",d:"Pendiente para borrar",v:1000,wallet:"nequi",paymentState:"scheduled"}];
          S.wallets[0].balance-=5000; all();save();
        }""")
        assert page.evaluate("[S.g[0].paymentState,S.wallets[0].balance,expenseLegacyDebitTotal()]")==["legacy-debit",70000,5000]
        expect(page.locator("#wallet-summary")).to_contain_text("Diferencia$0")
        expect(page.locator("#wallet-legacy-debit-note")).to_contain_text("$5.000")
        page.evaluate("""()=>{
          showTab("gas"); window.MotoTabs?.select("gas","history");
          $("gft").value="moto"; $("gfm").value="2027-01"; renderHist();
        }""")
        page.locator('#hist .expense-row-buttons [data-a=d][data-id="411"]').evaluate('(button)=>{button.click();button.click()}')
        assert page.evaluate("[S.g.length,S.wallets[0].balance]")==[1,70000]
        page.locator('#hist .expense-row-buttons [data-a=p][data-id="410"]').evaluate('(button)=>button.click()')
        expect(dialog).to_contain_text("no vuelve a descontarlo")
        dialog.locator("#expense-payment-confirm").click()
        expect(dialog).to_be_hidden()
        assert page.evaluate("[S.g[0].paymentState,S.wallets[0].balance,expenseLegacyDebitTotal()]")==["paid",70000,0]
        expect(page.locator("#wallet-summary")).to_contain_text("Diferencia$0")

        page.evaluate("""()=>{window.MotoTabs?.select("gas","register");$("dictation-panel").hidden=false}""")
        for sample in ("Registré menos 25000 de gasolina","−25000 de gasolina","$-25.000 de gasolina","25.000,50 de gasolina","25,000 de gasolina",
                       "25.000 o 35.000 de gasolina","veinticinco y treinta mil de gasolina","25/000 de gasolina"):
            page.locator("#expense-dictation").fill(sample)
            page.locator("#parse-expense").click()
            if page.locator("#expense-draft-discard").is_visible():
                page.locator("#expense-draft-discard").click()
            expect(page.locator("#gv")).to_have_value("")
            expect(page.locator("#expense-amount-error")).to_contain_text("No pude confirmar un valor positivo")
        for sample, expected in [("25.000 de gasolina","$25.000"),("treinta y dos mil quinientos de gasolina","$32.500")]:
            page.locator("#expense-dictation").fill(sample)
            page.locator("#parse-expense").click()
            if page.locator("#expense-draft-discard").is_visible():
                page.locator("#expense-draft-discard").click()
            expect(page.locator("#gv")).to_have_value(expected)
            expect(page.locator("#expense-amount-error")).to_be_hidden()
        assert page.evaluate("S.g.length===1")
        assert not errors, errors
        page.close()
    print("PASS: scheduled, cash/budget dates, storage rollback, legacy debit, no duplicate, no pending refund, dictation 320/390/430")
