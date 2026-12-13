"""Verify Saldo protagonista, three indicators, and the read-only weekly preview."""
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]/"public"
host="moto-month-duo.test"
def route(r):
    u=urlsplit(r.request.url); f=(root/(u.path.lstrip("/") or "index.html")).resolve()
    if u.hostname!=host or not f.is_relative_to(root) or not f.is_file():return r.abort()
    if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)
with sync_playwright() as w:
 b=w.webkit.launch()
 for width,height,theme in [(320,740,"dark"),(402,874,"dark"),(430,932,"light"),(812,390,"dark")]:
    p=b.new_page(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
    p.route("**/*",route)
    p.clock.set_fixed_time(datetime(2026,12,12,15,tzinfo=timezone.utc))
    p.goto("https://"+host)
    expect(p.locator("#fixed-pace-text")).to_have_count(0)
    expect(p.locator("#fixed-status")).to_have_text("Sin presupuesto para este mes")
    expect(p.locator("#today")).to_have_text("SEM 50 SÁB | 12 - 12 - 26")
    expect(p.locator("#today")).to_have_attribute("datetime","2026-12-12")
    expect(p.locator("#home-month-title")).to_have_text("Disponible")
    expect(p.locator("#ruta-hero-month")).to_have_count(0)
    expected_font=min(41.25,max(27,width*.0855))
    assert abs(float(p.locator("#in").evaluate("e=>parseFloat(getComputedStyle(e).fontSize)"))-expected_font)<.1
    assert p.locator("#in").evaluate("""e=>{
       const r=document.createRange();r.selectNodeContents(e);
       const text=r.getBoundingClientRect(), btn=e.parentElement.getBoundingClientRect();
       return Math.abs((text.left+text.right-btn.left-btn.right)/2)<1;
    }""")
    p.get_by_role("button",name="Abrir calendario: 8 de 21 días hábiles").tap()
    expect(p.locator("#fixed-calendar")).to_have_attribute("open","")
    expect(p.locator("#fixed-calendar-month")).to_be_focused()
    expect(p.locator("#fixed-calendar-count")).to_have_text("21 días hábiles")
    p.locator("#home-fixed-progress > summary").tap()
    expect(p.locator("#home-fixed-progress")).not_to_have_attribute("open","")
    p.evaluate("""()=>{$("fixed-calendar").open=false;}""")
    assert p.evaluate("""()=>{
      const date=$("today"), box=date.getBoundingClientRect(), range=document.createRange();
      range.selectNodeContents(date);
      const text=range.getBoundingClientRect();
      return box.top >= $("cst").getBoundingClientRect().bottom &&
        text.width<=box.width+1 && parseFloat(getComputedStyle(document.querySelector(".home-card-grid")).rowGap)===3;
    }"""),(theme,width)

    p.evaluate("""()=>{
      const d='2026-12-12';S.openingBalances={'2026-12':325400};
      S.d=[{id:51,f:d,app:'Didi',ing:82200,com:8000,day:1}];S.k={[d]:{km:50,h:5}};
      S.b.cat={Internet:80000,Mercado:250000};S.b.payDays={Internet:20};
      S.vehicleObligations=[
        {id:'jan',name:'Revisión',date:'2026-12-21',amount:125000},
        {id:'dec',name:'Parqueadero',date:'2026-12-13',amount:45000}
      ];
      buildBud();all();loadDay();
      window.baselineDuo=JSON.stringify(S);
    }""")
    expect(p.locator("#fixed-status")).to_have_text("−$53.800")
    expect(p.locator("#fixed-days-mini")).to_have_text("8/21")
    expect(p.locator("#in")).to_have_text("$399.000")
    expect(p.locator("#home-fixed-progress > summary :is(progress,.fixed-bar)")).to_have_count(0)
    expect(p.locator("#home-balance-rounding")).to_be_hidden()
    meta=p.locator("#home-fixed-progress > summary :is(.home-goal-cell,#fixed-month-left)")
    expect(meta).to_have_count(3)
    expect(meta.locator(":scope > span")).to_have_text(["Falta","Vs. meta","Días hábiles"])
    expect(p.locator("#fixed-metrics")).to_have_count(0)
    assert meta.evaluate_all("""els=>{
      const rs=els.map(e=>e.getBoundingClientRect());
      const cols=rs.map(r=>r.left).sort((a,b)=>a-b);
      const summary=els[0].closest('summary').getBoundingClientRect();
      const firstValue=els[0].querySelector('b,strong').getBoundingClientRect();
      return rs.every((r,i)=>{
        const e=els[i], css=getComputedStyle(e);
        const v=e.querySelector('b,strong').getBoundingClientRect();
        return r.width>0&&Math.abs(r.width-rs[0].width)<1&&Math.abs(r.height-rs[0].height)<1&&
          Math.abs(r.top-rs[0].top)<1&&Math.abs(v.top-firstValue.top)<1&&
          r.left>=summary.left-.01&&r.right<=summary.right+.01&&
          css.backgroundColor==='rgba(0, 0, 0, 0)'&&css.borderTopWidth==='0px'&&css.boxShadow==='none';
      })&&cols.slice(1).every((c,i)=>c-cols[i]>=rs[0].width-.01);
    }"""),(theme,width)
    assert p.evaluate("""()=>{
      const a=document.querySelector('#t-ini .hero'), b=document.querySelector('#home-fixed-progress');
      const ar=a.getBoundingClientRect(),br=b.getBoundingClientRect();
      return ar.bottom<=br.top&&Math.abs(ar.width-br.width)<1&&getComputedStyle(a).backgroundColor==='rgba(0, 0, 0, 0)'&&
             document.documentElement.scrollWidth<=innerWidth+1;
    }"""),(theme,width)
    payments=p.locator("#home-payment-summary")
    expect(payments.locator("thead th")).to_have_text(["Semana","Fecha","Concepto","Monto"])
    expect(payments.locator("tbody[data-week-start='2026-12-07'] th[scope=rowgroup]")).to_have_text("50")
    assert payments.locator("tbody").count()>=2
    assert payments.locator("tbody + tbody tr:first-child td").first.evaluate("e=>parseFloat(getComputedStyle(e).borderTopWidth)>=2")
    expect(payments.locator("tbody[data-week-start='2026-12-07'] tr").first.locator("td")).to_have_text(["13 dic","Parqueadero","$45.000"])
    assert p.locator("#ruta-payments").evaluate("e=>Boolean(e.compareDocumentPosition(document.querySelector('#wishlist-open'))&Node.DOCUMENT_POSITION_FOLLOWING)")
    p.locator("#balance-exact-open").tap()
    expect(p.locator("#balance-exact-lines dd")).to_have_text(["$325.400","+$74.200","$399.600"])
    expect(p.locator("#home-balance-rounding")).to_be_visible()
    p.keyboard.press("Escape")
    expect(p.locator("#balance-exact-open")).to_be_focused()
    p.locator("#home-fixed-progress > summary").tap()
    expect(p.locator("#fixed-breakdown")).to_be_visible()
    expect(p.locator("#fixed-breakdown")).to_contain_text("Ya generaste, neto")
    expect(p.locator("#fixed-breakdown")).to_contain_text("Debías llevar a hoy")
    p.locator("#fixed-calendar > summary").tap()
    expect(p.locator("#fixed-calendar-year")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    p.locator("#home-fixed-progress > summary").tap()
    expect(p.locator("#fixed-status")).to_be_visible()
    assert p.evaluate("window.baselineDuo===JSON.stringify(S)")
    print(f"PASS Saldo protagonista, tres indicadores y pagos por semana · {width} {theme}")
    p.close()
 b.close()
