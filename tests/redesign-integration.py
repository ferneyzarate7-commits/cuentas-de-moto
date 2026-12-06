"""Read-only integration smoke for the two redesigned panels and mobile return paths."""
import os
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="redesign-panels.test"
widths=[320,390,430]
engine=os.environ.get("MOTO_ENGINE","webkit")
theme=os.environ.get("MOTO_THEME","dark")
shots=os.environ.get("MOTO_DESIGN_SHOTS")
with sync_playwright() as w:
    b=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    for width in widths:
        p=b.new_page(viewport={"width":width,"height":844},device_scale_factor=2,
            is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
        p.set_default_timeout(12000)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        def route(req):
            url=urlsplit(req.request.url);f=root/(url.path[1:] or "index.html")
            if url.netloc!=host or f.parent!=root or not f.is_file(): return req.abort()
            return req.fulfill(path=f)
        p.route("**/*",route)
        errors=[];p.on("pageerror",lambda error:errors.append(str(error)))
        p.goto("http://"+host)
        assert p.locator('meta[name=release]').get_attribute('content')=="moto-perfil-en-ajustes-20261206"
        p.evaluate("""()=>{
          S.mo={marca:'Suzuki',linea:'Gixxer FI ABS',anio:'2024',color:'Azul',placa:'ABC00X',cilindraje:155,combustible:'Gasolina',servicio:'Particular'};
          S.odo={value:38000,date:'2026-12-06',km:0};
          S.m=[{id:11,c:'Aceite y filtro',f:'2026-11-20',km:37000,v:78000,int:2000}];
          S.vehicleObligations=[{id:'demo-1',name:'SOAT',date:'2027-01-26',amount:360000},
           {id:'demo-2',name:'Tecnomecánica',date:'2027-01-26',amount:240000},{id:'demo-3',name:'Impuesto vehicular',date:'2027-02-20',amount:180000}];
          all();
          window.redesignBaseline=JSON.stringify(S);
        }""")
        moto=p.locator("#moto-trigger");moto.click()
        sheet=p.locator("dialog.d-shell[open]")
        expect(sheet).to_have_count(1)
        assert sheet.evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
        expect(p.locator("#moto-hero-title")).to_be_visible()
        expect(p.locator("#moto-hero-title")).to_have_text("Gixxer FI ABS")
        assert p.locator("#moto-hero-title").evaluate("(e)=>parseFloat(getComputedStyle(e).fontSize)>=23")
        expect(sheet).to_contain_text("38.000")
        expect(p.locator("#moto-close")).to_be_focused()
        if shots and width==390: p.screenshot(path=Path(shots)/f"Mi-moto-{engine}-{theme}.png",animations="disabled")
        p.keyboard.press("Escape")
        expect(moto).to_be_focused()
        expect(sheet).to_have_count(0)
        settings=p.locator("#settings-menu > summary");settings.click()
        expect(sheet).to_have_count(1)
        expect(p.locator("[data-settings-route=costos]")).to_be_in_viewport(ratio=.9)
        expect(p.locator(".d-row[data-settings-route=respaldo]")).to_be_in_viewport(ratio=.9)
        expect(p.locator("#settings-title")).to_be_visible()
        expect(p.locator("[data-settings-route=cuenta]")).to_contain_text("Sin sesión")
        assert sheet.evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
        expect(p.locator("#settings-close")).to_be_focused()
        if shots and width==390: p.screenshot(path=Path(shots)/f"Ajustes-{engine}-{theme}.png",animations="disabled")
        for key in ('Shift+Tab','Tab','Tab','Shift+Tab'):
            p.keyboard.press(key)
            assert sheet.evaluate("(e)=>e.contains(document.activeElement)")
        p.keyboard.press("Escape")
        expect(settings).to_be_focused()
        p.locator('nav [data-t=reg]').click()
        assert p.locator("#i_Didi").evaluate("(e)=>getComputedStyle(e).textAlign")=="center"
        assert p.evaluate("JSON.stringify(S)===window.redesignBaseline")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not errors,errors
        print(f"{engine} {theme} {width}px: both panels, focus, closed return, immutable navigation, centered income.")
        p.close()
    b.close()
