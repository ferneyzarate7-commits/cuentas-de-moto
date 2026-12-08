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

with sync_playwright() as w:
    b=w.webkit.launch()
    for width,theme in ((320,"dark"),(390,"dark"),(430,"dark"),(390,"light")):
        p=b.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,10,16,tzinfo=timezone.utc))
        errors=[]; p.on("pageerror",lambda e:errors.append(str(e)))
        def route(r):
            u=urlsplit(r.request.url); f=root/(u.path.lstrip("/") or "index.html")
            if u.netloc!=host or f.parent!=root or not f.is_file():return r.abort()
            if f.name=="supabase.js":return r.fulfill(body=auth,content_type="application/javascript")
            r.fulfill(path=f)
        p.route("**/*",route)
        p.goto("https://"+host)
        p.evaluate("""()=>{
            Object.assign(S,{d:[{id:1,f:'2026-12-08',app:'Didi',ing:800000,com:80000,day:1}],vehicleObligations:[], k:{},x:{},g:[
              {id:2,f:'2026-12-08',c:'Gasolina',v:70000},{id:3,f:'2026-12-10',c:'Mantenimiento',v:50000},
              {id:4,f:'2026-12-10',c:'Gastos fijos',v:20000}]});
            Object.assign(S.s,{dias:20,gmode:'real',mmode:'real',fmode:'real'});
            Object.assign(S.b,{cat:{Arriendo:1300000,Internet:140000,Comida:300000},e:[
              {id:5,f:'2026-12-08',c:'Arriendo',v:1300000}],
              payDays:{Arriendo:5,Internet:12},cycles:{},paidOutside:[],occurrenceMarks:[]});
            buildBud();all();loadDay();
         }""")
        expect(p.locator("#fixed-metrics")).to_have_text("Neto a hoy$600.000Meta a hoy$676.667")
        expect(p.locator("#fixed-status")).to_have_text("Faltan $76.667 para ir al día")
        expect(p.locator("#fixed-days")).to_have_text("7 de 18 días hábiles")
        expect(p.locator("#sd")).to_have_value("20")
        p.locator("#home-fixed-progress > summary").tap()
        expect(p.locator("#fixed-breakdown")).not_to_contain_text("Inmaculada Concepción")
        expect(p.locator("#home-activity-dates")).to_be_hidden()
        p.locator(".expense-value-toggle").tap()
        expect(p.locator("#home-expense-details")).to_be_visible()
        expect(p.locator("#home-expense-details .home-expense-period")).to_have_count(0)
        p.locator(".expense-value-toggle").tap()
        p.locator('#ichips [data-p="semana"]').tap()
        expect(p.locator("#home-activity-dates")).to_have_text("07/12 · 10/12")
        p.locator('#ichips [data-p="hoy"]').tap()
        expect(p.locator("#home-activity-dates")).to_be_hidden()
        expect(p.locator("#fixed-breakdown")).to_contain_text("$1.740.000")
        expect(p.locator("#fixed-breakdown")).to_contain_text("$1.140.000")
        assert p.locator("#wishlist-open").is_visible()
        p.locator("#fixed-calendar > summary").tap()
        expect(p.locator(".fixed-calendar-month")).to_have_count(12)
        expect(p.locator("#fixed-calendar-year")).to_have_value("2026")
        dec=p.locator('[data-month="12"].fixed-calendar-month')
        dec.locator("summary").tap()
        expect(dec).to_contain_text("08/12 · Inmaculada Concepción")
        p.locator("#fixed-next-year").tap()
        expect(p.locator("#fixed-calendar-year")).to_have_value("2027")
        jan=p.locator('[data-month="01"].fixed-calendar-month')
        expect(jan.locator("summary")).to_have_text("enero1918")
        jan.locator("summary").tap()
        expect(jan).to_contain_text("11/01 · Reyes Magos")
        write(p,"fixed-calendar-year","2028")
        p.locator("#fixed-calendar-form").get_by_role("button",name="Ir",exact=True).tap()
        expect(p.locator('[data-month="02"].fixed-calendar-month summary')).to_have_text("febrero2120")
        expect(p.locator("#fixed-days")).to_have_text("7 de 18 días hábiles")
        no_clip(p,"#home-fixed-progress")
        p.evaluate("()=>{S.b.payDays={};S.b.cycles={};renderIni();}")
        expect(p.locator("#fixed-metrics")).to_have_text("Neto a hoy$600.000Meta a hoy$676.667")
        assert not errors,errors
        print("Meta y Lista secreta",width,theme,flush=True)
        p.close()
    file=b.new_page()
    file.goto((root/"cuentas-portatil.html").as_uri())
    expect(file.locator("#fixed-status")).to_have_text("Sin presupuesto para este mes")
    b.close()
