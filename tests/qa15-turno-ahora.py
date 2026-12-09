"""Mobile WebKit: one shift by default, local time on explicit tap and no autosave."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="turno-ahora.test"
with sync_playwright() as w:
    browser=w.webkit.launch()
    for width in (320,402):
        p=browser.new_page(viewport={"width":width,"height":874},is_mobile=True,has_touch=True,
                           color_scheme="dark",timezone_id="America/Bogota")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,9,18,37,tzinfo=timezone.utc))
        def route(r):
            u=urlsplit(r.request.url)
            f=root/(u.path.lstrip("/") or "index.html")
            if u.hostname!=host or not f.is_file() or f.parent!=root: return r.abort()
            if f.name=="supabase.js":
                return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
            r.fulfill(path=f)
        p.route("**/*",route)
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto("https://"+host+"/")
        p.locator('nav [data-t="reg"]').tap()
        expect(p.locator("#shift-options")).to_be_hidden()
        p.locator("#shift-toggle").tap()
        expect(p.locator("#shift-fields")).to_be_hidden()
        p.locator("#h").fill("7")
        p.locator("#shift-mode").check()
        expect(p.locator("#shift-second")).not_to_be_checked()
        expect(p.locator("#shift-extra")).to_be_hidden()
        expect(p.locator("#shift-end-1")).to_have_value("11:00")
        p.locator("#shift-start-1").fill("08:00")
        baseline=p.evaluate("JSON.stringify(S)")
        date=p.locator("#f").input_value()
        now=p.locator('[data-shift-now="shift-end-1"]')
        now.tap()
        expect(p.locator("#shift-end-1")).to_have_value("13:37")
        expect(p.locator("#shift-total")).to_contain_text("5 h 37 min")
        expect(p.locator("#f")).to_have_value(date)
        assert p.evaluate("JSON.stringify(S)")==baseline
        assert now.bounding_box()["height"]>=44
        assert p.locator(".shift-arrival").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        p.locator("#shift-end-1").fill("11:00")
        expect(p.locator("#shift-total")).to_contain_text("3 h 0 min")
        p.locator("#shift-mode").uncheck()
        expect(p.locator("#h")).to_have_value("7")
        p.evaluate("""()=>{S.k[$('f').value]={km:22,h:4,shifts:[['08:00','10:00'],['11:00','13:00']]};loadDay();}""")
        p.locator("#shift-toggle").tap()
        expect(p.locator("#shift-second")).to_be_checked()
        expect(p.locator("#shift-extra")).to_be_visible()
        p.locator('[data-shift-now="shift-end-2"]').tap()
        expect(p.locator("#shift-end-2")).to_have_value("13:37")
        expect(p.locator("#shift-total")).to_contain_text("4 h 37 min")
        assert not errors,errors
        print(f"PASS {width}px: un turno, hora local, edición y jornadas de dos turnos intactas.")
        p.close()
