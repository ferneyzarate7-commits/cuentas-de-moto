"""Dark-first visual regression for the iPhone Home Screen entry point."""
from datetime import datetime, timezone
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

repo=Path(__file__).resolve().parents[1]
public=repo/"public"
host="moto-disenio-audit5.test"
engine=os.getenv("MOTO_ENGINE","chromium")
screens=os.getenv("MOTO_AUDIT5_DESIGN_SHOTS")
with sync_playwright() as w:
    browser=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.getenv("CHROMIUM",str(repo.parent/"moto-preview/chromium")))
    for width, theme in [(320,"dark"),(390,"dark"),(430,"dark"),(390,"light")]:
        p=browser.new_page(viewport={"width":width,"height":844},color_scheme=theme,is_mobile=True,has_touch=True,timezone_id="America/Bogota")
        p.set_default_timeout(8000)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,6,17,tzinfo=timezone.utc))
        errors=[]
        p.on("pageerror",lambda e: errors.append(str(e)))
        def route(r):
            u=urlsplit(r.request.url)
            f=public/(u.path[1:] or "index.html")
            if u.netloc!=host or f.parent!=public or not f.is_file():return r.abort()
            if f.name=="supabase.js":return r.fulfill(content_type="text/javascript",body="window.MotoCloud={currentUser:async()=>null};")
            return r.fulfill(path=f)
        p.route("**/*",route)
        p.goto(f"http://{host}")
        assert p.evaluate("getComputedStyle(document.documentElement).colorScheme")==theme
        p.evaluate("""() => {
          const f=iso(new Date());
          S.wallets=[{name:'Efectivo',balance:150000},{name:'Nequi',balance:173600},{name:'Billetera con nombre largo',balance:101700}];
          S.openingBalances={'2026-12':378204};
          S.d=[{id:21,f,app:'Didi',ing:111000,com:3300,day:1},{id:22,f,app:'Picap',ing:32000,com:0,day:1}];
          S.k={[f]:{km:61,h:4.5}};
          S.g=[{id:31,f,c:'Gasolina',v:25000,t:'moto',wallet:'nequi'}];
          S.b.cat={Internet:45000};S.b.payDays={Internet:3};
          setOdometer(38210);all();loadDay();
        }""")
        if screens and width==390 and theme=="dark":
            Path(screens).mkdir(parents=True,exist_ok=True)
            p.screenshot(path=Path(screens)/f"inicio-{engine}.png",animations="disabled")
        expect(p.locator('#home-month-title')).to_have_text("Saldo del mes")
        expect(p.locator('#home-activity-title')).to_have_text("Actividad de hoy")
        # Transformed/composited bounds may differ by a tiny subpixel amount.
        # Require the declared target and allow only a rounding tolerance in pixels.
        assert p.locator("#ichips button").evaluate_all(
            "(a)=>a.every(b=>parseFloat(getComputedStyle(b).minHeight)>=44 && b.getBoundingClientRect().height>=43.95)"
        )
        p.locator('#ichips [data-p="cal"]').tap()
        expect(p.locator('#ichips [aria-pressed="true"]')).to_have_text("Este mes")
        expect(p.locator('#home-activity-title')).to_have_text("Actividad del mes")
        expect(p.locator('#home-activity-dates')).to_have_text("01/12 · 06/12")
        expect(p.locator('#home-month-title')).to_have_text("Saldo del mes")
        assert p.evaluate("""() => {
          const a=[...document.querySelectorAll('#imini > .tile,.home-operations > section')].map(n=>n.getBoundingClientRect());
          return a.length===6 && a.every(r=>Math.abs(r.height-a[0].height)<1&&Math.abs(r.width-a[0].width)<1)
        }""")
        assert p.locator('.home-actions button').evaluate_all("""(a)=>{
          const r=a.map(e=>e.getBoundingClientRect());
          return r.every(i=>i.height>=44&&Math.abs(i.width-r[0].width)<1&&Math.abs(i.top-r[0].top)<1);
        }""")
        p.locator("#wallet-toggle").tap()
        expect(p.locator("#wallet-summary .wallet-metric")).to_have_count(3)
        assert p.locator("#wallet-summary").evaluate("""e=>{
          const [a,b,d]=Array.from(e.children,n=>n.getBoundingClientRect());
          return (Math.abs(a.y-b.y)<1 && Math.abs(a.width-b.width)<1 && d.y>a.y && d.width>a.width*1.8);
        }""")
        if screens and width==390 and theme=="dark":
            p.locator('#wallet-title').scroll_into_view_if_needed()
            p.screenshot(path=Path(screens)/f"cuadre-{engine}.png",animations="disabled")
        p.evaluate("""()=>{S.openingBalances={'2026-12':999999999999999};S.wallets[0].balance=-999999999999999;all()}""")
        bounds=p.evaluate("""()=>{
          for(const el of document.querySelectorAll('.balance-equation .big,#wallet-summary .wallet-metric > b')){
             const cell=el.getBoundingClientRect(),r=document.createRange();r.selectNodeContents(el);
             if([...r.getClientRects()].some(t=>t.left<cell.left-1||t.right>cell.right+1))return [el.id,el.textContent,cell.left,cell.right,getComputedStyle(el).whiteSpace,[...r.getClientRects()].map(t=>[t.left,t.right])];
          }
          return document.documentElement.scrollWidth<=innerWidth+1;
        }""")
        assert bounds is True,(engine,width,theme,"extreme amount overflow",bounds)
        p.locator('nav [data-t=reg]').tap()
        expect(p.locator('#shift-options')).to_be_hidden()
        expect(p.locator('#xb')).to_be_visible()
        assert p.locator("#approws input").evaluate_all("(a)=>a.length>=6&&a.every(b=>getComputedStyle(b).textAlign==='center')")
        p.locator('#i_Didi').focus()
        assert p.locator('#i_Didi').evaluate("e=>getComputedStyle(e).textAlign==='center'")
        expect(p.locator('#i_Didi')).to_have_value('$111.000')
        if screens and width==390 and theme=="dark":
            p.locator('#journey-meta-title').scroll_into_view_if_needed()
            p.screenshot(path=Path(screens)/f"jornada-{engine}.png",animations="disabled")
        p.locator('nav [data-t=res]').tap()
        p.locator('#chips [data-p="cal"]').tap()
        expect(p.locator('#chips [aria-pressed="true"]')).to_have_text("Este mes")
        assert not errors,errors
        p.close()
        print(f"{engine}: {theme} {width}px, symmetric cards, centered amounts, correct controls and contained balances",flush=True)
    browser.close()
