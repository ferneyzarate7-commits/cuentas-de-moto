"""WebKit checks for the visual-only unified canvas; no production data/network."""
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime,timezone
import os
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]/"public"
host="fondo-moto.test"
shots=os.getenv("MOTO_FLAT_SHOTS")
def route(r):
    u=urlsplit(r.request.url)
    f=(root/(u.path.lstrip("/") or "index.html")).resolve()
    if u.hostname!=host or not f.is_relative_to(root) or not f.is_file():return r.abort()
    if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)

views={
 "ini":["#ichips","#imini .tile:not(.jornada-tile)","#t-ini .home-operation","#ruta-payments"],
 "reg":["#t-reg .work-toggle","#t-reg .journey-meta","#t-reg .journey-app-card","#t-reg .journey-save"],
 "gas":["#t-gas .work-toggle","#expense-register"],
 "res":["#chips","#t-res .finance-section","#t-res .finance-details"],
 "bud":["#budget-totals > .tile","#t-bud .budget-overview","#t-bud .budget-tools"],
}
clear="""els=>els.length>0&&els.every(e=>{
  const s=getComputedStyle(e);return s.backgroundImage==='none' && s.backgroundColor==='rgba(0, 0, 0, 0)' && s.boxShadow==='none';
})"""
with sync_playwright() as w:
 b=w.webkit.launch()
 for width,height,theme in [(320,720,"dark"),(402,874,"dark"),(430,932,"light"),(812,390,"dark")]:
    p=b.new_page(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
    p.route("**/*",route)
    p.clock.set_fixed_time(datetime(2026,12,12,15,tzinfo=timezone.utc))
    p.goto("https://"+host)
    p.evaluate("""()=>{
      const d='2026-12-12';S.openingBalances={'2026-12':325000};
      S.d=[{id:51,f:d,app:'Didi',ing:82000,com:8000,day:1}];S.k={[d]:{km:50,h:5}};
      S.b.cat={Internet:80000,Mercado:250000};S.b.payDays={Internet:20};buildBud();all();loadDay();
    }""")
    p.evaluate("window.skinState=JSON.stringify(S)")
    assert p.evaluate("""()=>{
      const color=e=>getComputedStyle(e).backgroundColor;
      return [document.documentElement,document.querySelector('.mast'),document.querySelector('nav')].every(e=>color(e)===color(document.body))
    }"""),(width,theme)
    for tab,selectors in views.items():
       button=p.locator(f'nav [data-t="{tab}"]')
       button.tap()
       expect(button).to_have_attribute("aria-current","page")
       expect(p.locator(f"#t-{tab}")).to_be_visible()
       for sel in selectors:
          assert p.locator(sel).evaluate_all(clear),(width,theme,sel,p.locator(sel).evaluate_all('els=>els.map(e=>[getComputedStyle(e).background,getComputedStyle(e).boxShadow])'))
       if tab=="ini":
          assert p.locator("#t-ini .hero, #home-fixed-progress").evaluate_all("""es=>{
            const bg=es.map(e=>getComputedStyle(e).backgroundColor);
            return bg[0]===bg[1]&&bg[0]!==getComputedStyle(document.body).backgroundColor;
          }""")
       assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),(width,tab)
       if shots and width==402:p.screenshot(path=Path(shots)/(tab+".png"),animations="disabled")
    p.locator('nav [data-t="gas"]').tap()
    assert p.locator("#expense-register input:not([type=hidden]):visible").first.evaluate("""e=>{
       const s=getComputedStyle(e);
       return s.backgroundColor!=='rgba(0, 0, 0, 0)'&&parseFloat(s.borderTopWidth)>0;
    }""")
    p.locator("#moto-trigger").tap()
    expect(p.locator("#moto-panel")).to_be_visible()
    assert p.locator("#moto-redesign .moto-hero").evaluate_all(clear)
    p.keyboard.press("Escape")
    p.locator("#settings-menu > summary").tap()
    expect(p.locator("#settings-dialog")).to_be_visible()
    assert p.locator("#settings-dialog").evaluate("e=>getComputedStyle(e).backgroundColor===getComputedStyle(document.body).backgroundColor")
    p.keyboard.press("Escape")
    p.locator('nav [data-t="ini"]').tap()
    for trigger,sheet in [
        ("#balance-exact-open","#balance-exact"),("#wallet-toggle","#ruta-wallet-sheet"),
        ("#ruta-open-agenda","#ruta-agenda-sheet"),("#wishlist-open","#wishlist-dialog"),("#cobrar-open","#cobrar-qr"),
    ]:
        p.locator(trigger).tap()
        modal=p.locator(sheet)
        expect(modal).to_be_visible()
        assert modal.evaluate("""e=>{
            const s=getComputedStyle(e);
            return s.backgroundColor===getComputedStyle(document.body).backgroundColor && s.backgroundImage==='none';
        }"""),(width,theme,sheet)
        if sheet=="#cobrar-qr":
            assert modal.locator("img").evaluate("e=>getComputedStyle(e).backgroundColor==='rgb(255, 255, 255)'")
            p.locator("#cobrar-close").tap()
        else:
            p.keyboard.press("Escape")
        expect(modal).to_be_hidden()
    assert p.evaluate("window.skinState===JSON.stringify(S)")
    print(f"PASS fondo continuo: {width} {theme}, cinco pestañas, Mi moto y Ajustes")
    p.close()
 b.close()
