"""Verify touch hit areas and action flow using an iPhone-sized standalone context.
Set MOTO_ENGINE=webkit for Playwright WebKit; default uses Chromium.
The WebKit runner simulates size, touch and launch mode, not physical iOS safe areas.
"""
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

public = Path(__file__).resolve().parents[1] / "public"
host = "moto-standalone.test"
def serve(route):
    u = urlsplit(route.request.url)
    file = public / (u.path[1:] or "index.html")
    return route.fulfill(path=file) if u.netloc == host and file.parent == public and file.is_file() else route.abort()

with sync_playwright() as w:
    engine = os.getenv("MOTO_ENGINE", "chromium")
    browser = w.webkit.launch() if engine == "webkit" else w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width, theme in [(320, "light"), (390, "dark"), (430, "light")]:
        profile = {**w.devices["iPhone 15 Pro"], "viewport":{"width":width,"height":844}}
        if engine != "webkit": profile.pop("default_browser_type", None)
        page = browser.new_page(**{k:v for k,v in profile.items() if k!="default_browser_type"},
            color_scheme=theme, timezone_id="America/Bogota")
        page.add_init_script("Object.defineProperty(navigator, 'standalone', {value:true});")
        page.clock.set_fixed_time(datetime(2026,12,6,17,tzinfo=timezone.utc))
        page.route("**/*", serve)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://{host}")
        assert page.locator('meta[name="apple-mobile-web-app-capable"]').get_attribute("content") == "yes"
        assert 'viewport-fit=cover' in page.locator('meta[name="viewport"]').get_attribute("content")
        page.evaluate("""() => {
          const dates=Array.from({length:18}, (_,i) => '2026-11-'+String(i+8).padStart(2,'0'));
          S.g=dates.map((f,i)=>({id:100+i,f,c:'Gasolina',v:12345+i,t:'moto'}));
          S.d=dates.map((f,i)=>({id:i+1,f,app:'Didi',ing:100000000,com:0,day:1}));
          S.k=Object.fromEntries(dates.map(f=>[f,{km:990.5,h:8.5}]));
          all();
        }""")
        for tab, hist, object_name in [('gas', 'hist', 'gasto'), ('reg', 'histI', 'jornada')]:
            page.locator(f'nav [data-t={tab}]').tap()
            page.locator(f'#t-{tab} [data-work-switch="history"]').tap()
            if tab=="gas":
                page.locator("#gfm").fill("2026-11")
            rows=page.locator(f"#{hist} tbody tr")
            expect(rows).to_have_count(18)
            # Last-row regression: even with the lower navigation on screen,
            # every visible action is directly tappable and stays inside the window.
            for row in [rows.last, rows.first]:
                button = row.locator('summary')
                button.scroll_into_view_if_needed()
                button.focus()
                page.keyboard.press('Enter')
                sheet=page.locator('#row-action-sheet')
                expect(sheet).to_be_visible()
                expect(button).to_have_attribute("aria-expanded","true")
                for action in sheet.get_by_role("button").all():
                    assert action.evaluate("""e=>{
                       const b=e.getBoundingClientRect(),t=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);
                       return b.height>=44 && b.x>=0 && b.right<=innerWidth+1 &&
                              b.y>=0 && b.bottom<=innerHeight+1 && e.contains(t);
                    }"""), (engine,width,tab,action.text_content())
                sheet.get_by_role("button",name="Cerrar").tap()
                expect(sheet).to_be_hidden()
                expect(button).to_be_focused()
                assert row.locator("time").evaluate("""t=>{
                  const r=document.createRange();r.selectNodeContents(t);
                  return r.getClientRects().length===1&&r.getBoundingClientRect().width<=t.closest('td').clientWidth;
                }""")
            button = rows.last.locator("summary")
            button.tap()
            if tab=="gas":
                sheet.get_by_role("button",name="Borrar gasto").tap()
                expect(sheet.get_by_role("button",name="¿Seguro?")).to_be_visible()
                sheet.get_by_role("button",name="¿Seguro?").tap()
            else:
                page.once("dialog",lambda dialog:dialog.accept())
                sheet.get_by_role("button",name="Borrar jornada").tap()
            expect(rows).to_have_count(17)
            expect(sheet).to_be_hidden()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
        page.close()
        print(f"{engine}: iPhone {width}px / {theme}, centered row controls and tappable actions above navigation")
    browser.close()
