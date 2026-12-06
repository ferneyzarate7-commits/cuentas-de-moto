"""Legacy paid cycle marks must not add a second line to actual cash payments."""
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="legacy-payments.test"
with sync_playwright() as pw:
    engine=os.getenv("MOTO_ENGINE","chromium")
    browser=pw.webkit.launch() if engine=="webkit" else pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,timezone_id="America/Bogota")
    page.clock.set_fixed_time(datetime(2026,12,6,17,tzinfo=timezone.utc))
    page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    def serve(route):
        url=urlsplit(route.request.url)
        file=root/(url.path[1:] or "index.html")
        if url.netloc!=host or file.parent!=root or not file.is_file(): return route.abort()
        if file.name=="supabase.js": return route.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="text/javascript")
        return route.fulfill(path=file)
    page.route("**/*",serve)
    page.goto("http://"+host)
    page.evaluate("""()=>{
      S.b.cat={Servicio:50000,Arriendo:100000,Internet:45000,Corte:35000,Otros:60000};
      S.b.cycles={Servicio:{days:60,start:'2026-10-20'}};
      S.b.payDays={Internet:1,Arriendo:15,Corte:5};
      S.b.e=[
        {id:1,f:'2026-12-05',c:'Servicio',wallet:'nequi',v:50000},
        {id:2,f:'2026-12-03',c:'Arriendo',v:100000},
        {id:3,f:'2026-12-03',c:'Internet',v:45000},
        {id:4,f:'2026-12-05',c:'Corte',v:35000},
        {id:5,f:'2026-12-04',c:'Otros',v:60000}];
      S.wallets=[{name:'Nequi',balance:101700}];
      S.b.occurrenceMarks=[{date:'2026-12-19',kind:'cycle',name:'Servicio'}];
      window.snap=()=>JSON.stringify([S.wallets,S.b.e,S.b.occurrenceMarks,calc(['2026-12-01','2026-12-06']).cashMovement]);
      window.before=snap(); all();
    }""")
    paid=page.locator(".paid-payments")
    expect(paid.locator(":scope > summary")).to_contain_text("$230.000")
    assert paid.locator(".next-payment-entry").filter(has_text="Servicio").count()==1
    expect(paid.locator("time",has_text="SÁB 05/12")).to_have_count(2)
    expect(paid.locator(".payment-paid-status")).to_have_count(4)
    assert page.evaluate("snap()===before")
    page.evaluate("save();")
    page.reload()
    expect(paid.locator(":scope > summary")).to_contain_text("$230.000")
    matches="recordedPaymentExpense(S.b.occurrenceMarks[0],S.b.e)?.id ?? null"
    assert page.evaluate(matches)==1
    for added in [
        "{id:6,f:'2026-12-04',c:'Servicio',v:50000}",
        "{id:6,f:'2026-12-04',c:'Servicio',v:50000,paymentState:'scheduled'}"
    ]:
        page.evaluate("S.b.e.push("+added+");")
        assert page.evaluate(matches)==(1 if 'scheduled' in added else None)
        page.evaluate("S.b.e.pop();")
    page.evaluate("S.b.e[0].v=49000;")
    assert page.evaluate(matches) is None
    page.evaluate("S.b.e[0].v=50000;S.b.e[0].budgetFixed=false;")
    assert page.evaluate(matches) is None
    page.evaluate("delete S.b.e[0].budgetFixed;S.b.occurrenceMarks[0].amount=50000;")
    assert page.evaluate(matches) is None  # preserve explicitly recorded external payments
    page.evaluate("delete S.b.occurrenceMarks[0].amount;S.b.occurrenceMarks[0].expenseId=1;")
    assert page.evaluate(matches)==1
    assert not errors, errors
    print("Legacy cycle: one payment on the cash date, $230,000, unchanged entries/wallet; ambiguous and explicit payments preserved.")
