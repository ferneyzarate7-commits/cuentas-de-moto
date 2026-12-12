"""End-to-end: gross rates, three nets, meaningful weeks, scoped finance, strict COP."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
import os
from playwright.sync_api import expect,sync_playwright

root=Path(os.environ.get("MOTO_QA_PUBLIC",Path(__file__).resolve().parents[1]/"public"))
host="integral-qa15.test"
with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,theme in ((320,"dark"),(390,"dark"),(430,"light")):
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,9,16,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        def route(req):
            u=urlsplit(req.request.url);asset=root/(u.path.lstrip("/") or "index.html")
            if u.netloc!=host or asset.parent!=root or not asset.is_file(): return req.abort()
            if asset.name=="supabase.js":return req.fulfill(body="window.MotoCloud={currentUser:async()=>null}",content_type="application/javascript")
            req.fulfill(path=asset)
        p.route("**/*",route);p.goto("https://"+host)
        calls=p.evaluate("""()=>{
          const f='2026-12-09';S.d=[{id:1,f,app:'Didi',ing:200000,com:20000,day:1}];
          S.k={[f]:{km:120,h:6}};S.x={};S.s.galon=30000;S.s.kmgal=120;S.s.mant=100;
          S.s.gmode='calc';S.s.mmode='calc';S.s.fmode='real';
          S.g=[{id:10,c:'Gasolina',v:40000,f},{id:11,c:'Mantenimiento',v:30000,f},{id:12,c:'Parqueadero ocasional',v:15000,f}];
          S.b.cat={Comida:420000};S.b.payDays={};S.b.cycles={};S.b.e=[];S.b.paidOutside=[];S.b.occurrenceMarks=[];
          S.vehicleObligations=[
            {id:'a',name:'Vencido anterior',date:'2026-11-27',amount:70000},
            {id:'b',name:'Primer pago',date:'2026-12-11',amount:10000},
            ...Array.from({length:5},(_,i)=>({id:'sem'+i,name:'Pago de semana '+(i+1),date:i<2?'2026-12-12':'2026-12-13',amount:1000})),
            {id:'c',name:'Segundo pago',date:'2026-12-31',amount:20000},
            {id:'d',name:'Tercer pago',date:'2027-01-08',amount:30000},
            {id:'e',name:'Cuarto pago',date:'2027-01-18',amount:40000},
            {id:'f',name:'Pago adicional',date:'2027-02-08',amount:50000}];
          S.openingBalances={'2026-12':100000};buildBud();all();loadDay();
          const original=calc;let count=0;calc=(...args)=>{count++;return original(...args);};renderIni();calc=original;return count;
        }""")
        assert calls==2,calls
        expect(p.locator(".gross-tile .gross-rate").nth(0)).to_contain_text("$33.333 /h")
        expect(p.locator(".gross-tile .gross-rate").nth(1)).to_contain_text("$1.667 /km")
        expect(p.locator("#home-journey-metrics")).to_have_text("120 Km | 6 Hr")
        expect(p.locator(".net-tile .num")).to_have_text("$95.000")
        expect(p.locator("#fixed-status")).to_have_text("−$10.000")
        p.locator(".net-basis-link").tap()
        expect(p.locator("#detail-body")).to_contain_text("Utilidad según ajustes$123.000")
        p.keyboard.press("Escape")
        p.locator("#ruta-open-agenda").tap()
        agenda=p.locator("#ruta-agenda-sheet")
        expect(agenda.locator("#next-payment > .payment-week-panel:not(.payment-more-weeks) > summary")).to_have_count(5)
        current=agenda.locator('[data-payment-panel="due-week-2026-12-07"]')
        expect(current).to_have_attribute("open","")
        expect(current.locator(":scope > summary")).to_contain_text("6 pagos")
        expect(current.locator(":scope > summary")).to_contain_text("$15.000")
        expect(current.locator(".next-payment-entry")).to_have_count(6)
        assert current.locator("time").evaluate_all("times=>times.map(x=>x.dateTime)")==[
            "2026-12-11","2026-12-12","2026-12-12","2026-12-13","2026-12-13","2026-12-13"]
        expect(current.get_by_text("Vencido anterior",exact=True)).to_have_count(0)
        future=agenda.locator('[data-payment-panel="due-week-2026-12-28"]')
        expect(future).not_to_have_attribute("open","")
        expect(future.locator(":scope > summary")).to_contain_text("1 pago")
        expect(future.locator(":scope > summary")).to_contain_text("$20.000")
        expect(future.get_by_text("Segundo pago",exact=True)).to_be_hidden()
        future.locator(":scope > summary").tap()
        expect(future.get_by_text("Segundo pago",exact=True)).to_be_visible()
        p.evaluate("renderIni()")
        expect(future).to_have_attribute("open","")
        future.locator(":scope > summary").press("Enter")
        expect(future).not_to_have_attribute("open","")
        expect(agenda.locator(".next-payment-entry",has_text="Vencido anterior")).to_contain_text("Semana 48")
        expect(agenda.locator(".agenda-week-card",has_text="Primer pago").locator(":scope > summary")).to_contain_text("SEMANA 50")
        expect(agenda.locator(".agenda-week-card",has_text="Segundo pago").locator(":scope > summary")).to_contain_text("SEMANA 53")
        expect(agenda.locator(".agenda-week-card",has_text="Tercer pago").locator(":scope > summary")).to_contain_text("SEMANA 1")
        expect(agenda.get_by_text("Sin pagos",exact=True)).to_have_count(0)
        expect(agenda.get_by_text("Pago adicional",exact=True)).to_be_hidden()
        agenda.locator(".payment-more-weeks > summary").tap()
        extra=agenda.locator('.agenda-week-card',has_text="Pago adicional")
        expect(extra.locator(":scope > summary")).to_contain_text("SEMANA 6")
        expect(extra.get_by_text("Pago adicional",exact=True)).to_be_hidden()
        extra.locator(":scope > summary").tap()
        expect(extra.get_by_text("Pago adicional",exact=True)).to_be_visible()
        p.keyboard.press("Escape")
        p.locator('nav [data-t="res"]').tap()
        expect(p.locator(".finance-cost-table")).to_have_count(1)
        expect(p.locator(".finance-cost-table tr",has_text="Gasolina")).to_have_count(1)
        p.locator(".finance-details",has=p.locator("#kv")).locator("summary").tap()
        p.locator(".cost-share-toggle").tap()
        expect(p.locator(".finance-cost-table th",has_text="% de costos")).to_have_count(1)
        expect(p.locator("#ievo time")).to_have_attribute("datetime","2026-12-09")
        p.locator('#chips [data-p="ant"]').tap()
        assert p.locator("#ievo time").count()>1
        assert p.locator("#ievo time").last.get_attribute("datetime")=="2026-11-30"
        expect(p.locator("#finance-month-panel")).not_to_have_attribute("open","")
        p.evaluate("""()=>{
          window.planBefore=JSON.stringify(S.b);
          $('obn').value='b';
          const first=$('bcat').querySelector('input[id^=ba_]');
          first.value='25,50';first.dispatchEvent(new Event('input',{bubbles:true}));$('saveB').click();
        }""")
        expect(p.locator('#bcat input[id^="ba_"]').first).to_have_attribute("aria-invalid","true")
        assert p.evaluate("JSON.stringify(S.b)===planBefore")
        # Simulate wider system glyphs independent of the runner's fonts.
        p.add_style_tag(content="#imini .amount-text {letter-spacing: .12em !important;}")
        p.evaluate("""()=>{S.d[0].ing=123456789;S.g[0].v=120000000;showTab('ini');renderIni();}""")
        expect(p.locator(".gross-tile .amount-text")).to_have_text("$123.456.789")
        # Wait for the actual font/animation-frame fit, like a user opening
        # Inicio. Check glyph bounds, not just whether the page can scroll.
        p.evaluate("document.fonts.ready.then(() => true)")
        fit_details = """selector=>Array.from(document.querySelectorAll(selector),e=>{
          const r=document.createRange();r.selectNodeContents(e);
          const box=e.getBoundingClientRect();
          const rects=Array.from(r.getClientRects(),x=>({left:x.left,right:x.right,width:x.width}));
          return {text:e.textContent,font:getComputedStyle(e).fontSize,whiteSpace:getComputedStyle(e).whiteSpace,width:box.width,
                  rects, fits:getComputedStyle(e).whiteSpace==="nowrap" && box.width>0 && rects.length===1 &&
                    rects[0].left>=box.left-0.5 && rects[0].right<=box.right+0.5};
        })"""
        selector="#imini :is(.gross-tile,.net-tile,.expense-tile) .amount-text"
        try:
            p.wait_for_function(f"selector=>({fit_details})(selector).length===3 && ({fit_details})(selector).every(x=>x.fits)",arg=selector,timeout=2500)
        except Exception as exc:
            raise AssertionError((width,theme,p.evaluate(fit_details,selector))) from exc
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        # One accordion and one total even across two months or two years.
        p.clock.set_fixed_time(datetime(2026,11,30,16,tzinfo=timezone.utc))
        p.evaluate("""()=>{
          S.vehicleObligations=[
            {id:'nov',name:'Pago noviembre',date:'2026-11-30',amount:45000},
            {id:'dic',name:'Pago diciembre',date:'2026-12-02',amount:35000},
            {id:'dic2',name:'Fin de año',date:'2026-12-31',amount:20000},
            {id:'ene',name:'Año nuevo',date:'2027-01-02',amount:30000}];
          renderIni();
        }""")
        p.locator("#ruta-open-agenda").tap()
        boundary=agenda.locator('[data-payment-panel="due-week-2026-11-30"]')
        expect(boundary).to_have_attribute("open","")
        expect(boundary.locator(".payment-week-title > strong")).to_have_text("30 nov–6 dic")
        expect(boundary.locator(".agenda-week-period")).to_have_text("SEMANA 49 · 2 pagos")
        expect(boundary.locator(".agenda-week-total")).to_have_text("$80.000")
        expect(boundary.locator(".agenda-month-divider")).to_have_text(["noviembre","diciembre"])
        assert boundary.locator("time").evaluate_all("times=>times.map(x=>x.dateTime)")==["2026-11-30","2026-12-02"]
        new_year=agenda.locator('[data-payment-panel="due-week-2026-12-28"]')
        expect(new_year).not_to_have_attribute("open","")
        expect(new_year.locator(".payment-week-title > strong")).to_have_text("28 dic–3 ene")
        expect(new_year.locator(".agenda-week-total")).to_have_text("$50.000")
        new_year.locator("summary").tap()
        expect(new_year.locator(".agenda-month-divider")).to_have_text(["diciembre 2026","enero 2027"])
        assert all("ACTUAL" not in title for title in agenda.locator(".agenda-week-card .payment-week-title").all_text_contents())
        assert agenda.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        assert not errors,errors
        p.close();print(f"QA15 funciones {width} {theme}",flush=True)
    browser.close()
