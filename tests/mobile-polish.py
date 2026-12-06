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
        assert page.locator(".home-card-grid").evaluate("""grid => {
            const cards = [...grid.querySelectorAll('#imini > .tile,.home-operations > .home-operation')];
            const x = cards[0].getBoundingClientRect();
            const cssSize = e => parseFloat(getComputedStyle(e).fontSize);
            const sizes = cards.map(c => ({
                title: cssSize(c.querySelector('h2')),
                main: cssSize(c.querySelector('.num,.home-operation-value')),
                bounds:c.getBoundingClientRect()
            }));
            const main = sizes[0].main;
            const reserve = grid.querySelector('#running-cost-open');
            return sizes.length === 6 && sizes.every(s => s.title === sizes[0].title && s.main === main &&
                Math.abs(s.bounds.height-x.height)<1 && Math.abs(s.bounds.width-x.width)<1) &&
                Math.abs(cssSize(reserve) - main*.7)<.1;
        }"""), width
        assert page.locator(".balance-equation").evaluate("""grid => {
            const labels=[...grid.querySelectorAll(':scope > div > span')];
            const vals=[...grid.querySelectorAll('.big')];
            const size=e=>parseFloat(getComputedStyle(e).fontSize);
            const bounds=vals.map(e=>e.getBoundingClientRect());
            const center=r=>(r.top+r.bottom)/2;
            return labels.length===3 && labels.every(e=>size(e)===size(labels[0]) && size(e)<=11) &&
              bounds.every(r=>Math.abs(r.width-bounds[0].width)<1 && Math.abs(center(r)-center(bounds[0]))<1) &&
              vals.every(e=>size(e)===size(vals[0]) && size(e)<=17);
        }"""), width
        fonts=page.locator(".home-summary").evaluate("""root => {
            const signature=e=>{
                const s=getComputedStyle(e);
                return [s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.letterSpacing,s.fontVariantNumeric].join('|');
            };
            const titles=[...root.querySelectorAll('.balance-equation > div > span,.home-card-grid h2')];
            const values=[...root.querySelectorAll('.balance-equation .big,#imini .num,.home-operation > .home-operation-value')];
            return [titles.map(signature),values.map(signature)];
        }""")
        assert all(len(group)==9 and len(set(group))==1 for group in fonts), (width,fonts)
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
        page.locator("#row-action-sheet").get_by_role("button",name="Cerrar").tap()
        expect(menu).to_be_focused()
        page.locator("nav [data-t=ini]").click()
        page.evaluate('statusText("✓ Sincronizado con tu cuenta")')
        expect(page.locator("#cst")).to_contain_text("Sincronizado")
        assert page.locator(".mast .app-brand").count()==0
        sync_alignment = page.locator("#cst").evaluate("""n => {
            const header = n.closest('header');
            return [getComputedStyle(n).textAlign, n.getBoundingClientRect().left,
               header.getBoundingClientRect().left, getComputedStyle(header).paddingLeft];
        }""")
        assert sync_alignment[0]=='left' and abs(sync_alignment[1]-sync_alignment[2]-float(sync_alignment[3][:-2])) < 2, sync_alignment
        moto = page.get_by_role("button", name="Abrir Mi moto")
        expect(moto).to_have_text("🏍️")
        page.evaluate("window.scrollTo({top: 900, behavior: 'instant'})")
        before_scroll = page.evaluate("window.scrollY")
        moto.tap()
        expect(page.get_by_role("dialog", name="Mi moto", exact=True)).to_be_visible()
        expect(page.locator("#moto-close")).to_be_focused()
        expect(moto).to_have_attribute("aria-expanded", "true")
        expect(page.locator("#ttl")).to_have_text("INICIO")
        expect(page.locator("nav [data-t=ini]")).to_have_attribute("aria-current","page")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), width
        expect(page.locator("#t-mot")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#moto-panel")).to_be_hidden()
        expect(moto).to_have_attribute("aria-expanded", "false")
        expect(moto).to_be_focused()
        assert page.evaluate("window.scrollY") == before_scroll
        print(f"{width}px: textos completos, botón centrado y panel de Mi moto")
    assert not errors, errors
    browser.close()
