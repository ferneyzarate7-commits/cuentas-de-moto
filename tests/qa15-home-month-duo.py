"""Verify the two-panel Home design and unframed, percentage-free Home summary with synthetic data."""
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
    p.evaluate("""()=>{
      const d='2026-12-12';S.openingBalances={'2026-12':325400};
      S.d=[{id:51,f:d,app:'Didi',ing:82200,com:8000,day:1}];S.k={[d]:{km:50,h:5}};
      S.b.cat={Internet:80000,Mercado:250000};S.b.payDays={Internet:20};buildBud();all();loadDay();
      window.baselineDuo=JSON.stringify(S);
    }""")
    expect(p.locator("#fixed-status")).to_have_text("−$53.800")
    expect(p.locator("#fixed-days-mini")).to_have_text("8/21 días hábiles")
    expect(p.locator("#in")).to_have_text("$399.000")
    expect(p.locator("#home-fixed-progress > summary :is(progress,.fixed-bar)")).to_have_count(0)
    expect(p.locator("#home-balance-rounding")).to_be_hidden()
    geometry=p.evaluate("""()=>{
      const r=document.querySelector('#t-ini .hero').getBoundingClientRect();
      const s=document.querySelector('#home-fixed-progress').getBoundingClientRect();
      const a=document.querySelector('#in').getBoundingClientRect();
      const b=document.querySelector('#fixed-month-left b').getBoundingClientRect();
      return {ok:Math.abs(r.width-s.width)<1 && Math.abs(r.height-s.height)<1 && r.right<s.left &&
        Math.abs(r.top-s.top)<1 && Math.abs(a.top-b.top)<1 && document.documentElement.scrollWidth<=innerWidth+1, boxes:[r,s,a,b].map(o=>o.toJSON()), scroll:document.documentElement.scrollWidth};
    }""")
    assert geometry["ok"],(width,theme,geometry)
    assert p.locator("#t-ini .hero,#home-fixed-progress,.balance-equation,#fixed-metrics").evaluate_all("""es=>es.every(e=>{
        const s=getComputedStyle(e);return s.backgroundColor==='rgba(0, 0, 0, 0)'&&
         s.backgroundImage==='none'&&s.borderTopColor==='rgba(0, 0, 0, 0)';
    })""")
    assert p.locator("#t-ini .hero .ruta-hero-head,#home-fixed-progress .fixed-top").evaluate_all(
        "es=>es.length===2&&es.every(e=>getComputedStyle(e).justifyContent==='center')")
    assert "vs. meta" in p.locator("#fixed-status").evaluate("e=>getComputedStyle(e,'::after').content")
    assert p.locator("#t-ini .balance-equation > div:last-child").evaluate("e=>getComputedStyle(e).borderInlineStartWidth==='0px'")
    p.locator("#balance-exact-open").tap()
    expect(p.locator("#balance-exact-lines dd")).to_have_text(["$325.400","+$74.200","$399.600"])
    expect(p.locator("#home-balance-rounding")).to_be_visible()
    p.keyboard.press("Escape")
    expect(p.locator("#balance-exact-open")).to_be_focused()
    p.locator("#home-fixed-progress > summary").tap()
    expect(p.locator("#fixed-breakdown")).to_be_visible()
    p.locator("#fixed-calendar > summary").tap()
    expect(p.locator("#fixed-calendar-year")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    p.locator("#home-fixed-progress > summary").tap()
    expect(p.locator("#fixed-status")).to_be_visible()
    assert p.evaluate("window.baselineDuo===JSON.stringify(S)")
    print(f"PASS resumen sin contornos ni porcentaje · {width} {theme}")
    p.close()
 b.close()
