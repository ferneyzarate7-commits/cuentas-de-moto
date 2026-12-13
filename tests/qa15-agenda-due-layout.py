"""Inicio date and agenda entries, using synthetic obligations only."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]/"public"
host = "agenda-layout.test"
with sync_playwright() as w:
    b=w.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(402,"light")):
        p=b.new_page(viewport={"width":width,"height":874},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,30,16,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        def route(req):
            u=urlsplit(req.request.url); f=root/(u.path.lstrip("/") or "index.html")
            if u.netloc!=host or not f.is_file() or f.parent!=root: return req.abort()
            if f.name=="supabase.js":
                return req.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
            req.fulfill(path=f)
        p.route("**/*",route); p.goto("https://"+host)
        p.evaluate("""() => {
            S.b.cat={};S.b.e=[];S.b.paidOutside=[];S.b.occurrenceMarks=[];
            S.vehicleObligations=[
              {id:'d',name:'Obligación con nombre largo para pantallas estrechas',date:'2027-01-03',amount:3100000},
              {id:'v',name:'Vencido',date:'2026-12-29',amount:38000},
              {id:'b',name:'Pago B',date:'2027-01-02',amount:950000},
              {id:'a',name:'Pago A',date:'2027-01-01',amount:1250000},
              {id:'c',name:'Parqueadero mensual',date:'2027-01-02',amount:2900000}];
            all();
        }""")
        home=p.locator("#home-payment-summary")
        expect(home.locator("thead th")).to_have_text(["Semana","Fecha","Concepto","Monto"])
        expect(home.locator("time")).to_have_count(4)
        expect(home.locator("time").nth(1)).to_have_attribute("datetime","2027-01-01")
        expect(home.locator("time").nth(1)).to_have_text("1 ene 2027")
        expect(home.locator("tbody th[scope=rowgroup]")).to_have_text(["53"])
        assert home.evaluate("""e=>{
            const th=e.querySelector('th[scope=rowgroup]'), label=th.querySelector('.home-due-week-label');
            const h=th.getBoundingClientRect(), l=label.getBoundingClientRect();
            const clear=el=>getComputedStyle(el).backgroundColor==='rgba(0, 0, 0, 0)';
            return Number(th.rowSpan)===4 && clear(e) && clear(th) && getComputedStyle(th).verticalAlign==='middle'
                && Math.abs((h.top+h.bottom-l.top-l.bottom)/2)<1.5;
        }"""),(width,theme)

        expect(home.locator(".home-due-late")).to_have_count(1)
        expect(home.locator(".home-due-amount").nth(1)).to_have_text("$1.250.000")
        expect(home.get_by_role("checkbox")).to_have_count(0)
        p.locator("#ruta-open-agenda").tap()
        frame=p.locator("#ruta-agenda-sheet")
        month=frame.locator("#agenda-selected-month")
        toggle=month.get_by_role("switch")
        expect(month).to_have_attribute("data-due-month","2026-12")
        expect(toggle).not_to_be_checked()
        expect(month.locator("table")).to_have_count(1)
        expect(month.locator("tfoot")).to_contain_text("$38.000")
        expect(month.locator('.agenda-preview-rows')).to_have_count(0)
        toggle.check()
        expect(month.locator(".agenda-preview-rows time")).to_have_count(4)
        expect(month.locator(".agenda-preview-rows input")).to_have_count(0)
        expect(month.locator("tfoot")).to_contain_text("$38.000")
        expect(month.locator("table")).to_have_count(1)
        assert toggle.evaluate("(el) => el.closest('label').getBoundingClientRect().bottom <= document.querySelector('#agenda-selected-month table').getBoundingClientRect().top")
        assert toggle.evaluate("(el) => el.closest('label').getBoundingClientRect().height >= 44")
        # Reproduce the missing switch at mid-month, then return to month-end.
        p.clock.set_fixed_time(datetime(2026,12,13,16,tzinfo=timezone.utc))
        p.evaluate("renderIni()")
        expect(toggle).to_be_visible()
        expect(toggle).to_be_checked()
        toggle.uncheck()
        expect(month.locator(".agenda-preview-rows time")).to_have_count(0)
        toggle.check()
        expect(month.locator(".agenda-preview-rows time")).to_have_count(4)
        expect(month.locator("tfoot")).to_contain_text("$38.000")
        p.clock.set_fixed_time(datetime(2026,12,30,16,tzinfo=timezone.utc))
        p.evaluate("renderIni()")
        expect(toggle).to_be_checked()
        toggle.uncheck()
        expect(month.locator(".agenda-preview-rows time")).to_have_count(0)
        frame.locator('[data-agenda-month="2027-01"]').tap()
        expect(month).to_have_attribute("data-due-month","2027-01")
        expect(month.locator("thead th")).to_have_text(["Sem","Fecha","Concepto","Monto","Pago"])
        expect(month.locator("tfoot")).to_contain_text("$8.200.000")
        week=month.locator('tbody[data-week-start="2026-12-28"]')
        assert week.evaluate("""el=>{
          const th=el.querySelector('th[scope=rowgroup]'), h=th.getBoundingClientRect(), l=th.firstElementChild.getBoundingClientRect();
          return th.rowSpan===4 && Math.abs((h.top+h.bottom-l.top-l.bottom)/2)<1.5;
        }""")
        rows=week.locator(".agenda-due-entry")
        expect(rows).to_have_count(4)
        expect(week.get_by_text("Marcar pagado",exact=True)).to_have_count(0)
        expect(week.get_by_text("Parqueadero",exact=True)).to_be_visible()
        expect(week.get_by_role("checkbox",name="Marcar como pagado: Parqueadero",exact=True)).to_have_attribute("data-name","Parqueadero mensual")
        p.add_style_tag(content="#agenda-selected-month .agenda-payment-label {font-size:1.2em; letter-spacing:.025em;}")
        dims=rows.evaluate_all("""items=>{
            const rect=e=>e.getBoundingClientRect();
            const ink=el=>{
                const range=document.createRange();range.selectNodeContents(el);
                return [...range.getClientRects()];
            };
            const dims=items.map(e=>{
                const row=rect(e),name=rect(e.querySelector('.agenda-payment-name')),
                      date=rect(e.querySelector('.agenda-payment-date time')),
                      amount=rect(e.querySelector('.agenda-payment-amount')),
                      input=rect(e.querySelector('.agenda-pay-control input')),
                      control=rect(e.querySelector('.agenda-pay-control'));
                const nameInk=ink(e.querySelector('.agenda-payment-label'));
                const moneyInk=ink(e.querySelector('.agenda-payment-amount'));
                return nameInk.length>0 && moneyInk.length>0 && nameInk.every(x=>x.left>=name.left-.5 && x.right<=name.right-2) &&
                       moneyInk.every(x=>x.left>=amount.left-.5 && x.right<=amount.right+.5) &&
                       date.right<=name.left+.5 && name.right<=amount.left+.5 && amount.right<=control.left+.5 &&
                       control.width>=43.9 && control.height>=43.9 && input.width>0 && input.height>0 && control.right<=row.right+.5 &&
                       [amount.right,control.right].every(Number.isFinite);
            });
            const rightEdges=items.map(e=>rect(e.querySelector('.agenda-payment-amount')).right);
            return {ok:dims.every(Boolean) && Math.max(...rightEdges)-Math.min(...rightEdges)<.5, details:items.map(e=>[...e.querySelectorAll(".agenda-payment-name,time,.agenda-payment-amount,.agenda-pay-control,.agenda-pay-control input")].map(x=>rect(x).toJSON()))};
        }""")
        assert dims["ok"],(width,dims["details"])
        assert month.locator("thead").evaluate("""e=>{
          const ink=el=>{const r=document.createRange();r.selectNodeContents(el);return r.getBoundingClientRect()};
          const headers=[...e.querySelectorAll("th")].map(ink);
          return headers.slice(1).every((r,i)=>r.left-headers[i].right>=3);
        }""")
        # The check icon is a real labelled checkbox, not a decorative icon click.
        week.get_by_role("checkbox",name="Marcar como pagado: Pago A").tap()
        expect(home.locator("tbody tr:not(.home-due-late) time").first).to_have_attribute("datetime","2027-01-02")
        expect(home.locator("tbody tr:not(.home-due-late)")).to_have_count(3)
        expect(home).not_to_contain_text("Pago A")
        assert p.evaluate("S.b.occurrenceMarks.length===1 && S.b.e.length===0")
        p.evaluate("S.vehicleObligations=S.vehicleObligations.filter(p=>p.id==='v');all();")
        expect(home.locator("time")).to_have_count(1)
        expect(home.locator(".home-due-late")).to_contain_text("Vencido")
        p.clock.set_fixed_time(datetime(2027,1,4,16,tzinfo=timezone.utc))
        p.evaluate("""() => {
            S.vehicleObligations.push({id:'feb-mid',name:'Pago fuera de la primera semana',date:'2027-02-15',amount:51000});
            renderIni();
        }""")
        expect(toggle).to_be_visible()
        expect(toggle).not_to_be_checked()
        before=p.evaluate("JSON.stringify(S.b)")
        toggle.check()
        expect(month.locator(".agenda-preview-title")).to_contain_text("Primera semana de febrero · 1–7 · sin pagos")
        expect(month.locator(".agenda-preview-rows time")).to_have_count(0)
        assert p.evaluate("JSON.stringify(S.b)")==before
        frame.locator('[data-agenda-month="2027-02"]').tap()
        expect(month.get_by_text("Pago fuera de la primera semana",exact=True)).to_be_visible()
        assert not errors,errors
        p.close()
        print(f"PASS Inicio y Agenda {width} {theme}",flush=True)
    b.close()
