"""Deleting a paid expense and its explicit budget mark is one protected operation."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/"public"
host="qa-destino-marca.test"
with sync_playwright() as w:
    browser=w.webkit.launch()
    for width, mark_kind in ((320,"outside"),(402,"cycle")):
        p=browser.new_page(viewport={"width":width,"height":850},is_mobile=True,has_touch=True,color_scheme="dark",timezone_id="America/Bogota")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,9,15,tzinfo=timezone.utc))
        def route(req):
            url=urlsplit(req.request.url)
            f=root/(url.path[1:] or "index.html")
            if url.hostname!=host or not f.is_file() or f.parent!=root:return req.abort()
            if f.name=="supabase.js":return req.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
            req.fulfill(path=f)
        p.route("**/*",route)
        p.goto("https://"+host); p.set_default_timeout(6000)
        p.evaluate("""kind=>{
          window.key=kind==='cycle'?'occurrenceMarks':'paidOutside';
          S.b.cat={Internet:45000};S.b.payDays=kind==='cycle'?{}:{Internet:10};
          S.b.cycles=kind==='cycle'?{Internet:{start:'2026-12-10',days:30}}:{};
          S.b.e=[{id:603,f:'2026-12-08',c:'Internet',v:45000,n:'Pago programado',budgetFixed:true,paymentState:'paid',wallet:'nequi'}];
          const mark={name:'Internet',month:'2026-12',date:'2026-12-10',paidAt:'2026-12-08',amount:45000,budgetFixed:true,expenseId:603};
          S.b[key]=[{...mark,...(kind==='cycle'?{kind:'cycle'}:{})}];
          S.wallets=[{name:'Nequi',balance:155000}];
          S.vehicleObligations=[];
          all(); save({requireLocal:true});
          showTab('gas');window.MotoTabs.select('gas','history');$('gft').value='personal';$('gfm').value='2026-12';renderHist();
          window.state=()=>JSON.stringify([S.b,S.wallets]);
          window.snapshot=state();
        }""",mark_kind)
        dialog=p.locator("#linked-delete-dialog")
        def open_delete():
            p.locator("#hist .expense-row-menu summary").tap()
            p.locator("#row-action-sheet").get_by_role("button",name="Borrar gasto").tap()
            expect(dialog).to_be_visible()
        open_delete()
        expect(dialog.get_by_role("button",name="Cancelar")).to_be_focused()
        dialog.get_by_role("button",name="Cancelar").tap()
        assert p.evaluate("state()===snapshot")
        open_delete()
        p.evaluate("S.b[key][0]={...S.b[key][0],amount:46000}")
        dialog.get_by_role("button",name="Borrar gasto y quitar marca").tap()
        expect(dialog.get_by_role("status")).to_contain_text("cambiaron")
        assert p.evaluate("S.b.e.length===1 && S.wallets[0].balance===155000")
        p.evaluate("S.b[key][0]={...S.b[key][0],amount:45000}")
        dialog.get_by_role("button",name="Cancelar").tap()
        open_delete()
        p.evaluate("""()=>{window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('QA','QuotaExceededError')};}""")
        selection=dialog.get_by_role("button",name="Borrar gasto y "+("conservar" if mark_kind=="outside" else "quitar")+" marca")
        selection.tap()
        expect(dialog.get_by_role("status")).to_contain_text("Nada se borró")
        assert p.evaluate("state()===snapshot")
        p.evaluate("()=>{Storage.prototype.setItem=window.realSet}")
        selection.tap()
        expect(dialog).not_to_be_visible()
        assert p.evaluate("S.b.e.length===0 && S.wallets[0].balance===200000")
        if mark_kind=="outside":
            assert p.evaluate("""()=>{const mark=S.b[key][0];return mark.expenseId===undefined&&mark.expenseDetached===true&&mark.amount===45000&&mark.paidAt==='2026-12-08'&&
              recordedPaymentExpense(mark,[{id:52,f:'2026-12-08',c:'Internet',v:45000,paymentState:'paid'}])===undefined}""")
            expect(p.locator(".paid-payments > summary")).to_contain_text("$45.000")
        else:
            assert p.evaluate("!S.b[key].length && nextBudgetPayment(new Date(),'2026-12').some(p=>p.kind==='cycle'&&p.name==='Internet'&&p.amount===45000)")
        p.reload()
        assert p.evaluate("S.b.e.length===0 && S.wallets[0].balance===200000")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        print(f"PASS {width}px: {mark_kind}, cancelar, conflicto, reversión, reintento y persistencia")
        p.close()
