"""Approved Ajustes: routing, isolated writes and destructive confirmation in a synthetic browser."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="redesign-settings.test"
def route(r):
    url=urlsplit(r.request.url)
    f=root/(url.path.lstrip("/") or "index.html")
    return r.fulfill(path=f) if url.netloc==host and f.parent==root and f.is_file() else r.abort()

with sync_playwright() as w:
    engine=os.getenv("MOTO_ENGINE","chromium")
    b=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width,theme in ((320,"dark"),(390,"dark"),(430,"light")):
        p=b.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,
                     timezone_id="America/Bogota")
        p.set_default_timeout(6000)
        p.route("**/*",route)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto("http://"+host)
        panel=p.locator("#settings-dialog")
        trigger=p.locator("#settings-menu > summary")
        close=p.locator("#settings-close")
        back=p.locator("#settings-dialog .d-back")
        p.evaluate("""()=>{
           S.s.galon=15500;S.s.kmgal=120;
           S.s.rateRanges=[1000,2000,15000,20000];
           S.s.com.Didi=15;
           all();
        }""")
        initial=p.evaluate("JSON.stringify(S)")
        trigger.click()
        expect(panel).to_be_visible()
        expect(close).to_be_focused()
        expect(p.get_by_role("heading",name="Ajustes",exact=True)).to_be_visible()
        assert p.locator("[data-settings-route]").filter(visible=True).count()==6
        def go(name):
            if back.is_visible():
                back.click()
            p.locator(f'[data-settings-view=index] [data-settings-route={name}]').click()
            expect(p.locator(f'[data-settings-view={name}]')).to_be_visible()
            assert panel.evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
        go("costos")
        p.locator("#sg").fill("15.55")
        p.locator("#settings-save-costs").click()
        expect(p.locator("#sg")).to_be_focused()
        assert p.evaluate("JSON.stringify(S)")==initial
        back.click()
        expect(p.locator("[data-settings-route=costos]")).to_be_focused()
        go("metas")
        p.locator("#smeta").fill("1100")
        p.locator("#settings-save-goals").click()
        assert p.evaluate("[S.s.rateRanges[0],S.s.galon]")==[1100,15500]
        go("costos")
        expect(p.locator("#sg")).to_have_value("15.55")
        p.locator("#sg").fill("16500")
        p.evaluate("""()=>{window.__settingsSet=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new Error("prueba");};}""")
        p.locator("#settings-save-costs").click()
        assert p.locator("#sg").input_value() in ("16500","$16.500")
        assert p.evaluate("S.s.galon")==15500
        p.evaluate("()=>{Storage.prototype.setItem=window.__settingsSet;}")
        p.locator("#settings-save-costs").click()
        assert p.evaluate("S.s.galon")==16500
        go("apps")
        p.locator('#comis [data-app=Didi] > summary').click()
        p.locator("#cp_Didi").fill("125")
        p.locator("#settings-save-commissions").click()
        expect(p.locator("#cp_Didi")).to_be_focused()
        assert p.evaluate("S.s.com.Didi")==15
        p.locator("#cm_Didi").select_option("fix")
        p.locator("#cp_Didi").fill("3.500")
        p.locator("#settings-save-commissions").click()
        assert p.evaluate("[S.s.cm.Didi,S.s.cf.Didi]")==["fix",3500]
        expect(p.locator("#comis [data-app=Didi] summary")).to_contain_text("$3.500")
        go("limpiar")
        expect(p.locator("#reset-confirmation")).to_be_hidden()
        p.locator("#reset-data").click()
        expect(p.locator("#reset-word")).to_be_focused()
        expect(p.locator("#reset-confirm")).to_be_disabled()
        p.locator("#reset-word").fill("BORRAR")
        expect(p.locator("#reset-confirm")).to_be_enabled()
        go("respaldo")
        expect(p.locator("#export-empty")).to_be_visible()
        expect(p.locator("#csv")).to_be_visible()
        expect(p.locator("#imp")).not_to_be_visible()
        p.locator("#impb").locator("xpath=ancestor::details[1]/summary").click()
        expect(p.locator("#imp")).to_be_visible()
        go("limpiar")
        expect(p.locator("#reset-confirmation")).to_be_hidden()
        expect(p.locator("#reset-confirm")).to_be_disabled()
        p.keyboard.press("Escape")
        expect(panel).not_to_be_visible()
        expect(trigger).to_be_focused()
        p.locator('nav [data-t=gas]').click()
        p.locator('#t-gas [data-work-switch=register]').click()
        p.locator("#gt").select_option("moto")
        p.locator("#edit-categories").click()
        expect(panel).to_be_visible()
        expect(p.locator("#moto-categories")).to_be_visible()
        expect(p.locator("#gcl")).to_be_visible()
        close.click()
        expect(p.locator("#edit-categories")).to_be_focused()
        assert not errors,errors
        p.close()
        print(f"{engine}: {width}px {theme}, secciones, validación aislada, reversión, respaldos, confirmación y enfoque OK")
    b.close()
