"""Exercise R11 resume, disclosures, cloud-local separation and offline backup without real data."""
from datetime import datetime, timezone
from pathlib import Path
import re
from urllib.parse import urlsplit
import os
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="continuity.test"
auth="""
window.writes=0;
window.MotoCloud={
 currentUser:async()=>({id:'continuity-fixture',email:'test@example.invalid',user_metadata:{}}),
 readAccount:async()=>({version:window.writes,data:null}),
 writeAccount:async()=>({version:++window.writes}), signOut:()=>{}
};
"""
engine=os.getenv("MOTO_ENGINE","webkit")
with sync_playwright() as w:
    browser=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    for width in (320,390,430):
        context=browser.new_context(viewport={"width":width,"height":844},color_scheme="dark",
            timezone_id="America/Bogota",is_mobile=True,has_touch=True)
        page=context.new_page()
        page.clock.set_fixed_time(datetime(2026,12,7,4,58,tzinfo=timezone.utc))
        page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        def serve(route):
            url=urlsplit(route.request.url); f=root/(url.path.lstrip("/") or "index.html")
            if url.netloc!=host or f.parent!=root or not f.is_file(): return route.abort()
            if f.name=="supabase.js": return route.fulfill(body=auth,content_type="application/javascript")
            return route.fulfill(path=f)
        page.route("**/*",serve)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto("https://"+host)
        page.wait_for_function("cloudUser && !busy")
        page.evaluate("""()=>{
          S.b.cat={Internet:65000};S.b.payDays={Internet:10};S.b.cycles={};S.b.e=[];
          S.b.paidOutside=[];S.b.occurrenceMarks=[];S.vehicleObligations=[];
          S.d=[{id:1,f:'2026-12-06',app:'Didi',ing:120000,com:0,day:1}];S.k={'2026-12-06':{km:50,h:4.5}};
          S.s.meta=1250; all();
        }""")
        expect(page.locator("#home-journey-metrics")).to_have_text("50 Km | 4.5 Hr")
        page.locator("#ruta-open-agenda").tap()
        next_week=page.locator('[data-payment-panel="due-week-2026-12-07"]')
        expect(next_week.locator(":scope > summary")).to_be_visible()
        expect(next_week.locator(":scope > summary")).to_contain_text("SEMANA 50")
        expect(next_week).to_have_attribute("open","")
        next_week.locator(":scope > summary").tap()
        expect(next_week).not_to_have_attribute("open","")
        next_week.locator(":scope > summary").tap()
        expect(next_week).to_have_attribute("open","")
        page.evaluate("renderIni()")
        expect(next_week).to_have_attribute("open","")
        expect(next_week.locator(":scope > summary")).to_be_focused()
        next_week.locator(":scope > summary").tap()
        expect(next_week).not_to_have_attribute("open","")
        page.keyboard.press("Escape")
        page.evaluate("showTab('reg')")
        page.locator("#i_Didi").fill("1450")
        draft=page.locator("#i_Didi").input_value()
        date=page.locator("#f").input_value()
        page.clock.set_fixed_time(datetime(2026,12,7,5,3,tzinfo=timezone.utc))
        page.evaluate("window.dispatchEvent(new Event('pageshow'))")
        page.wait_for_function("!busy")
        expect(page.locator("#i_Didi")).to_have_value(draft)
        expect(page.locator("#f")).to_have_value(date)
        assert page.evaluate("JSON.stringify(S.k['2026-12-06'])")=='{"km":50,"h":4.5}'
        expect(page.locator("#today")).to_have_text("SEM 50 LUN | 07 - 12 - 26")
        page.evaluate("showTab('ini')")
        expect(page.locator("#home-journey-metrics")).to_have_text("0 Km | 0 Hr")
        expect(page.locator("#home-activity-dates")).to_be_hidden()  # La cabecera ya muestra la fecha de hoy.
        expect(next_week.locator("summary").first).to_contain_text("SEMANA 50")
        expect(next_week).to_have_attribute("open","")
        expect(page.locator('[data-payment-panel="due-week-2026-11-30"]')).to_have_count(0)
        # An explicit Home range is not rewritten on the next day or replaced by Hoy.
        page.locator('#ichips [data-p="cus"]').tap()
        page.locator("#ic1").fill("2026-12-05");page.locator("#ic2").fill("2026-12-06")
        page.clock.set_fixed_time(datetime(2026,12,8,5,3,tzinfo=timezone.utc))
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_function("!busy")
        expect(page.locator("#ic1")).to_have_value("2026-12-05")
        expect(page.locator("#ic2")).to_have_value("2026-12-06")
        expect(page.locator('#ichips [data-p="cus"]')).to_have_attribute("aria-pressed","true")
        # Local quota failure with healthy cloud: do not mislabel the previous cached copy.
        page.evaluate("""()=>{
          window.nativeSet=Storage.prototype.setItem;
          Storage.prototype.setItem=function(key,v){if(key===cacheKey)throw new DOMException('Synthetic quota','QuotaExceededError');return window.nativeSet.call(this,key,v)};
          S.s.meta=9999; queueSave();
        }""")
        page.wait_for_function("!busy && writes===1")
        expect(page.locator("#cst")).to_have_attribute("data-sync-state","synced")
        expect(page.locator("#cst")).to_have_attribute("data-local-copy","failed")
        expect(page.locator("#local-copy-notice")).to_contain_text("Tus datos están en la nube")
        expect(page.locator("#retry-local-copy")).to_be_visible()
        page.evaluate("()=>{Storage.prototype.setItem=window.nativeSet;}")
        page.locator("#retry-local-copy").tap()
        expect(page.locator("#local-copy-notice")).to_be_hidden()
        assert page.evaluate("writes===1 && storedJSON(cacheKey).data.s.meta===9999 && !localSaveFailed")
        context.set_offline(True)
        page.wait_for_function("!navigator.onLine")
        expect(page.locator("#offline-continuity")).to_be_visible()
        page.locator("#offline-open-backup").tap()
        expect(page.locator("#export-full")).to_be_visible()
        page.keyboard.press("Escape")
        context.set_offline(False)
        expect(page.locator("#offline-continuity")).to_be_hidden()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not errors,errors
        print(engine,width,"medianoche, borrador/rango, pagos abiertos, copia local y aviso offline")
        context.close()
    # WebKit's offline emulator also blocks file:// navigation on Linux.
    # Block every network URL in both engines and additionally set Chromium offline.
    context=browser.new_context(offline=(engine=="chromium"),color_scheme="dark")
    context.route(re.compile(r"^https?://"),lambda route:route.abort())
    page=context.new_page()
    net=[]
    page.on("request",lambda req:net.append(req.url) if req.url.startswith(("https://","http://")) else None)
    page.goto((root/"cuentas-portatil.html").as_uri())
    expect(page.locator("#home-journey-metrics")).to_be_visible()
    expect(page.locator("#offline-continuity")).to_be_hidden()
    expect(page.locator("#cst")).to_contain_text("Archivo local")
    assert not net,net
    print(engine,"HTML portátil ya descargado abre sin conexión y no llama a la red")
    browser.close()
