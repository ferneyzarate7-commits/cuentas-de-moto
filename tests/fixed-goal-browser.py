"""Verify budget pace and the monthly grid with synthetic iPhone data."""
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
        expect(p.locator("#fixed-status")).to_have_text("—")
        expect(p.locator("#fixed-metrics .fixed-metric")).to_have_count(2)
        assert p.locator("#fixed-metrics .fixed-metric").first.evaluate(
            "e=>{const a=e.getBoundingClientRect(),b=e.parentElement.lastElementChild.getBoundingClientRect();return a.bottom<=b.top+.5&&Math.abs(a.width-b.width)<1&&Math.abs(a.height-b.height)<1;}")
        expect(p.locator("#fixed-days")).to_have_text("7 de 21 días hábiles")
        expect(p.locator("#sd")).to_have_count(0)
        assert p.evaluate("""()=>{
          const holiday=periodBudgetGoal(['2026-12-08','2026-12-08'],new Date());
          const historical=periodBudgetGoal(['2026-11-30','2026-12-02'],new Date());
          const distinctDays=dailyBudgetGoal(S.s,'2026-11').days!==dailyBudgetGoal(S.s,'2026-12').days;
          const preview='2027-01';
          S.s.fijos=2100000;S.s.fmode='calc';
          S.k['2026-12-10']={km:1,h:1};S.k['2026-12-05']={km:1,h:1};
          const o=calc(['2026-12-01','2026-12-10']);
          S.s.fmode='real';
          S.s.dias=1;
          return holiday.days===0&&holiday.gross===0&&historical.days===3&&distinctDays
            && dailyBudgetGoal(S.s,preview).days===19 && dailyBudgetGoal().days===21
            && o.dias===3 && Math.round(o.fijos)===100000;
        }""")
        p.locator("#home-fixed-progress > summary").tap()
        expect(p.locator("#fixed-metrics")).to_be_hidden()
        expect(p.locator("#fixed-breakdown .fixed-bar")).to_have_count(2)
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
        expect(p.locator("#fixed-calendar-month")).to_have_value("11")
        expect(p.locator("#fixed-calendar-year")).to_have_value("2026")
        expect(p.locator("#fixed-calendar-count")).to_have_text("21 días hábiles")
        expect(p.locator('[aria-current="date"]')).to_have_text("10")
        expect(p.locator("#fixed-calendar-days tr").first.locator("td").nth(1)).to_have_attribute("data-day","2026-12-01")
        p.locator('[data-day="2026-12-08"] button').tap()
        expect(p.locator("#fixed-calendar-detail")).to_have_text("08/12 · Inmaculada Concepción")
        expect(p.locator('[data-day="2026-12-08"] button')).to_have_attribute("aria-pressed","true")
        if width==390 and theme=="dark" and os.getenv("MOTO_GRID_SCREENSHOT"):
          p.locator("#fixed-calendar").screenshot(path=os.environ["MOTO_GRID_SCREENSHOT"],animations="disabled")
        p.locator("#fixed-next-month").tap()
        expect(p.locator("#fixed-calendar-year")).to_have_value("2027")
        expect(p.locator("#fixed-calendar-month")).to_have_value("0")
        expect(p.locator("#fixed-calendar-count")).to_have_text("19 días hábiles")
        p.locator('[data-day="2027-01-11"] button').tap()
        expect(p.locator("#fixed-calendar-detail")).to_have_text("11/01 · Reyes Magos")
        p.locator("#fixed-calendar-month").select_option("11")
        p.locator('[data-day="2027-12-25"] button').tap()
        expect(p.locator("#fixed-calendar-detail")).to_have_text("25/12 · Navidad (fin de semana)")
        p.locator("#fixed-calendar-year").select_option("2028")
        p.locator("#fixed-calendar-month").select_option("1")
        expect(p.locator("#fixed-calendar-count")).to_have_text("21 días hábiles")
        expect(p.locator('[data-day="2028-02-29"]')).to_have_text("29")
        p.locator("#fixed-calendar-today").tap()
        expect(p.locator("#fixed-calendar-month")).to_have_value("11")
        expect(p.locator("#fixed-calendar-year")).to_have_value("2026")
        expect(p.locator("#fixed-calendar-today")).to_be_hidden()
        no_clip(p,"#fixed-calendar-grid")
        expect(p.locator("#fixed-days")).to_have_text("7 de 21 días hábiles")
        no_clip(p,"#home-fixed-progress")
        p.evaluate("()=>{S.b.payDays={};S.b.cycles={};renderIni();}")
        expect(p.locator("#fixed-status")).to_have_attribute("data-pace","ahead")
        # From the morning: net gap 80,000 and projections 12,000 + 8,000.
        p.clock.set_fixed_time(datetime(2026,12,9,13,tzinfo=timezone.utc))
        p.evaluate("""()=>{
          S.d=[{id:41,f:'2026-12-07',app:'Didi',ing:410000,com:10000,day:1}];
          S.k={'2026-12-07':{km:80,h:5},'2026-12-05':{km:250,h:8},'2026-12-08':{km:300,h:8}};
          S.g=[];S.b.e=[];S.b.cat={Servicios:1680000};
          Object.assign(S.s,{galon:18000,kmgal:120,mant:100,gmode:'real',mmode:'real'});
          renderIni();
        }""")
        expect(p.locator("#fixed-status")).to_have_text("−$100.000")
        p.evaluate("""()=>{S.g.push({id:51,f:'2026-12-09',c:'Gasolina',v:15000});renderIni();}""")
        expect(p.locator("#fixed-status")).to_have_text("−$95.000")
        p.evaluate("""()=>{S.g.push({id:52,f:'2026-12-09',c:'Mantenimiento',v:7000});renderIni();}""")
        expect(p.locator("#fixed-status")).to_have_text("−$102.000")
        p.evaluate("""()=>{
          S.d[0].ing=513000;
          S.k['2026-12-07'].km=150;
          S.g=[{id:51,f:'2026-12-09',c:'Moto',d:'Gasolina y mantenimiento',v:15000}];
          renderIni();
        }""")
        expect(p.locator("#fixed-status")).to_have_text("+$8.000")
        expect(p.locator("#fixed-status")).to_have_attribute("data-pace","ahead")
        expect(p.get_by_text("Gasolina y mantenimiento",exact=True)).to_have_count(1)
        expect(p.locator("#fixed-breakdown")).to_contain_text("No se suma otro estimado.")
        expect(p.locator("#fixed-breakdown")).to_contain_text("29%")
        p.locator("#home-fixed-progress > summary").tap()
        expect(p.locator("#fixed-metrics")).to_be_visible()
        expect(p.locator("#fixed-metrics strong")).to_have_text(["$488.000","$480.000"])
        expect(p.locator("#fixed-month-left b")).to_have_text("$1.192.000")
        assert abs(p.locator("#home-fixed-progress").bounding_box()["height"]-p.locator("#t-ini .hero").bounding_box()["height"]) < 1
        no_clip(p,"#fixed-metrics")
        expect(p.locator("#fixed-days-mini")).to_have_text("6/21 días hábiles")
        cards=p.locator("#fixed-metrics .fixed-metric")
        box_a,box_b=(cards.nth(i).bounding_box() for i in range(2))
        assert abs(box_a["width"]-box_b["width"])<1 and abs(box_a["height"]-box_b["height"])<1

        expect(p.locator("#fixed-breakdown")).to_be_hidden()
        no_clip(p,"#home-fixed-progress")
        p.evaluate("()=>{S.d[0].ing=478000;renderIni()}")
        expect(p.locator("#fixed-status")).to_have_text("−$27.000")
        expect(p.locator("#fixed-status")).to_have_attribute("data-pace","behind")
        expect(p.locator("#fixed-month-left b")).to_have_text("$1.227.000")
        p.evaluate("()=>{S.d[0].ing=513000;renderIni()}")
        p.evaluate("""()=>{S.g=[{id:51,f:'2026-12-09',c:'Gasolina',v:15000}];renderIni();}""")
        expect(p.locator("#fixed-status")).to_have_text("+$8.000")
        expect(p.locator("#fixed-status")).to_have_attribute("data-pace","ahead")
        for day in (8,12,13):
            p.clock.set_fixed_time(datetime(2026,12,day,16,tzinfo=timezone.utc))
            p.evaluate("renderIni()")
            expect(p.locator("#fixed-breakdown")).not_to_contain_text("No se suma otro estimado.")
        p.clock.set_fixed_time(datetime(2026,12,14,16,tzinfo=timezone.utc))
        p.evaluate("renderIni()")
        expect(p.locator("#fixed-status")).to_have_attribute("data-pace","behind")
        assert not errors,errors
        print("Meta y Lista secreta",width,theme,flush=True)
        p.close()
    file=b.new_page()
    file.goto((root/"cuentas-portatil.html").as_uri())
    expect(file.locator("#fixed-status")).to_have_text("Sin presupuesto para este mes")
    file.locator("#home-fixed-progress > summary").click()
    file.locator("#fixed-calendar > summary").click()
    expect(file.locator("#fixed-calendar-grid thead th")).to_have_count(7)
    b.close()
