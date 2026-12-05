"""Check unusually long values and one-tap tab navigation without accessing real data."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
origin = "http://moto-local.test/"
with sync_playwright() as playwright:
    engine = getattr(playwright, os.getenv("MOTO_ENGINE", "chromium"))
    browser = engine.launch(executable_path=os.getenv("CHROMIUM") or None)
    page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    def serve(route):
        url = route.request.url
        if not url.startswith(origin):
            return route.abort()
        asset = root / "public" / (urlparse(url).path.lstrip("/") or "index.html")
        return route.fulfill(path=asset) if asset.is_file() else route.fulfill(status=404, body="")
    page.route("**/*", serve)
    page.goto(origin)
    page.evaluate("""() => {
        const f = iso(new Date());
        S.d = [{id:31,f,app:'Didi',ing:1234567890123,com:0,km:0,h:0,day:1}];
        S.k = {[f]:{km:1234567.8,h:4.5}};
        S.g = [{id:32,f,c:'Gasolina',t:'moto',v:987654321012}];
        S.mo = {...S.mo, placa:'ABC123', linea:'REFERENCIASINESPACIOS'.repeat(9)};
        setOdometer(987654321);
        all();
    }""")
    for width in (320, 375, 402, 430, 1440):
        page.set_viewport_size({"width": width, "height": 740})
        page.locator("nav [data-t=ini]").click()
        expect(page.locator("#imini .net-tile h2")).to_have_text("Ingreso neto")
        assert page.locator("#imini").evaluate("""grid => {
            const cards = [...grid.children];
            const rects = cards.map(c => c.getBoundingClientRect());
            const amounts = cards.map(c => c.querySelector('.num').getBoundingClientRect());
            return rects.every(r => Math.abs(r.width-rects[0].width)<1 && r.height===rects[0].height)
              && amounts.every(a => Math.abs(a.top+a.height/2-amounts[0].top-amounts[0].height/2)<2);
        }"""), width
        for selector in ("#imini .tile-title", "#imini .num", "#imini .gross-rate", ".balance-equation .big",
                         ".home-operation h2", ".home-operation-value", "#running-cost-open"):
            assert page.locator(selector).evaluate_all("""els => els.every(e => {
                const range = document.createRange();
                range.selectNodeContents(e);
                if (!e.textContent.trim()) return true;
                const container = e.closest('.card').getBoundingClientRect();
                return [...range.getClientRects()].every(r => r.left >= container.left - 1 &&
                    r.right <= container.right + 1 && r.top >= container.top - 1 && r.bottom <= container.bottom + 1);
            })"""), (width, selector)
        page.locator("nav [data-t=reg]").click()
        page.locator("#t-reg [data-work-switch=history]").click()
        menu = page.locator("#histI .journey-row-menu summary").first
        menu.tap()
        expect(page.get_by_role("button",name="Editar jornada")).to_be_visible()
        assert menu.evaluate("""e => {
            const a=e.getBoundingClientRect(), b=e.querySelector('svg').getBoundingClientRect();
            return Math.abs(a.left+a.width/2-b.left-b.width/2)<1 &&
                   Math.abs(a.top+a.height/2-b.top-b.height/2)<1 &&
                   e.closest('td').getBoundingClientRect().width>=a.width;
        }"""), width
        page.locator("nav [data-t=ini]").click()
        moto = page.get_by_role("button", name="Abrir Mi moto")
        expect(moto).to_have_text("🏍️")
        page.evaluate("window.scrollTo({top: 900, behavior: 'instant'})")
        moto.tap()
        expect(page.locator("#ttl")).to_have_text("MI MOTO")
        assert page.locator("#ttl").evaluate("n => n.getBoundingClientRect().height === 1 && getComputedStyle(n).clipPath !== 'none'")
        expect(moto).to_have_attribute("aria-current", "page")
        assert page.evaluate("""() => window.scrollY === 0 &&
            getComputedStyle(document.getElementById('t-mot')).animationName === 'none'"""), width
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), width
        moto.tap()
        expect(page.locator("#t-mot")).to_be_visible()
        print(f"{width}px: aligned cards, full values, centered menu and instant motorcycle tab")
    assert not errors, errors
    browser.close()
