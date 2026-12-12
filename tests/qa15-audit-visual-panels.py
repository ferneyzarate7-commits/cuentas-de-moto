"""Synthetic dark iPhone PWA: chart, wallet, calendar, history, type, and bonus."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="moto-visual-panels.test"
def serve(r):
    u=urlsplit(r.request.url)
    f=root/(u.path.lstrip("/") or "index.html")
    if u.hostname!=host or not f.is_file() or not f.is_relative_to(root):
        return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    return r.fulfill(path=f)

with sync_playwright() as w:
    b=w.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(402,"light")):
        p=b.new_page(viewport={"width":width,"height":874},is_mobile=True,has_touch=True,
                     color_scheme=theme,timezone_id="America/Bogota")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,8,18,tzinfo=timezone.utc))
        p.route("**/*",serve)
        error=[]
        p.on("pageerror",lambda e:error.append(str(e)))
        p.goto("https://"+host)
        p.evaluate("""()=>{
            S.s.gmode='real';S.s.mmode='real';S.s.fmode='real';S.b.e=[];S.b.cat={};
            S.wallets=[{name:'Ahorro cuenta de la casa que tiene un nombre largo',balance:310000},
                       {name:'Ahorro cuenta de la moto que tiene un nombre largo',balance:120000},
                       {name:'Efectivo',balance:45000}];
            S.d=[{id:500,f:'2026-12-08',app:'Didi',ing:173000,com:0,day:1}];
            S.k={'2026-12-08':{km:65,h:4.5}};
            S.g=[{id:505,f:'2026-12-07',c:'Gasolina',v:1234567,wallet:'efectivo',d:'Prueba de importe ancho'}];
            all();loadDay();window.auditSnapshot=JSON.stringify(S);
        }""")
        p.locator("#wallet-toggle").tap()
        wallet=p.locator("#wallet-list")
        items=wallet.locator(".wallet-account")
        expect(items).to_have_count(3)
        assert abs(items.nth(0).bounding_box()["y"]-items.nth(2).bounding_box()["y"]) <= 1
        for name in ('Ahorro cuenta de la casa que tiene un nombre largo','Ahorro cuenta de la moto que tiene un nombre largo'):
            wallet.get_by_role("button",name=name,exact=True).tap()
            expect(p.locator("#wallet-name-reveal strong")).to_have_text(name)
            expect(wallet.get_by_role("button",name=name,exact=True)).to_have_attribute("aria-pressed","true")
        p.keyboard.press("Escape")
        p.locator("#home-fixed-progress > summary").tap()
        p.locator("#fixed-calendar > summary").tap()
        today=p.locator('#fixed-calendar [data-day="2026-12-08"] button')
        expect(today).to_have_attribute("aria-current","date")
        expect(p.locator(".fixed-calendar-legend li")).to_have_text(["Hoy","Festivo","Selección"])
        today.tap()
        expect(today).to_have_attribute("aria-pressed","true")
        assert today.evaluate("""el=>{let s=getComputedStyle(el);return s.boxShadow!=='none'&&s.outlineStyle!=='none'&&s.textDecorationLine.includes('underline')}""")
        p.locator("nav [data-t=gas]").tap()
        p.locator("#t-gas [data-work-switch=history]").tap()
        expect(p.locator("#hist time").first).to_have_text("07/12")
        expect(p.locator("#hist time").first).to_have_attribute("title","07/12/2026")
        expect(p.locator("#hist .expense-table-amount").first).to_have_text("$1.234.567")
        assert p.locator('#hist time').first.evaluate("e=>getComputedStyle(e).whiteSpace==='nowrap'&&e.offsetWidth<=e.closest('td').clientWidth")
        assert p.locator('#hist .expense-table-amount').first.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        p.locator("nav [data-t=res]").tap()
        p.locator('#chips [data-p="cal"]').tap()
        p.locator("#chart-days").tap()
        expect(p.locator("#chart-days")).to_have_attribute("aria-pressed","true")
        expect(p.locator("#chart-short")).to_have_attribute("aria-pressed","false")
        chart=p.locator("#ruta-trend-graphic")
        expect(chart.locator(".ruta-axis-zero")).to_have_text("$0")
        expect(chart.locator(".ruta-axis-top")).to_be_visible()
        expect(chart.locator(".ruta-axis-bottom")).to_be_visible()
        expect(chart.locator(".ruta-column time").first).to_have_text("01/12")
        expect(chart.locator(".ruta-column time").last).to_have_text("08/12")
        chart.locator('[data-chart-day="2026-12-07"]').tap()
        expect(chart.locator(".ruta-chart-value")).to_contain_text("$1.234.567")
        chart.locator(".ruta-chart-next").tap()
        expect(chart.locator(".ruta-chart-value")).to_contain_text("$173.000")
        p.locator("#moto-trigger").tap()
        moto_size=p.locator("#moto-hero-title").evaluate("e=>getComputedStyle(e).fontSize")
        p.keyboard.press("Escape")
        p.locator("#settings-menu > summary").tap()
        expect(p.locator("#settings-title")).to_be_visible()
        assert p.locator("#settings-title").evaluate("e=>getComputedStyle(e).fontSize")==moto_size
        p.keyboard.press("Escape")
        p.locator("nav [data-t=reg]").tap()
        p.locator("#i_Didi").tap()
        p.locator("#bonus-toggle").tap()
        p.locator('[data-bonus-kind="daily"]').tap()
        field=p.locator("#bonus-amount")
        field.fill("1234567")
        assert field.evaluate("""e=>{const x=e.getBoundingClientRect(), row=e.closest('.bonus-edit-fields').getBoundingClientRect();
        return x.width>row.width*.95 && x.bottom<=document.querySelector('#bonus-done').getBoundingClientRect().top }""")
        expect(p.locator("#bonus-preview")).to_contain_text("Bruto de DiDi: $1.407.567")
        expect(p.locator("#bonus-included-text")).to_have_text("Ya está en los $173.000")
        assert p.evaluate("JSON.stringify(S)===window.auditSnapshot")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not error,error
        print(f"PASS audit visual {width}px {theme}")
        p.close()
