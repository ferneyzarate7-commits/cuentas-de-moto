"""Audit computed typography on each app view without using account data."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "public"
ORIGIN = "http://moto-typography.test"
CHROMIUM = os.environ.get("CHROMIUM")

def asset(route):
    url = urlparse(route.request.url)
    if f"{url.scheme}://{url.netloc}" != ORIGIN:
        return route.abort()
    item = ROOT / (url.path.lstrip("/") or "index.html")
    return route.fulfill(path=item) if item.parent == ROOT and item.is_file() else route.fulfill(status=404)

def font(locator):
    return locator.evaluate("""e => {
        const s=getComputedStyle(e);
        return [s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.letterSpacing];
    }""")

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=CHROMIUM)
    page = browser.new_page(viewport={"width": 320, "height": 780}, is_mobile=True, has_touch=True)
    page.route("**/*", asset)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(ORIGIN)
    page.evaluate("""() => {
        const f=iso(new Date());
        S.d=[{id:11,f,app:'Didi',ing:123502764,com:0,km:0,h:0,day:1}];
        S.k={[f]:{km:195.7,h:4.5}};
        S.g=[{id:12,f,c:'Gasolina',t:'moto',v:991234567,d:'Nota larga para probar una fila de movimientos'}];
        S.b={...S.b,cat:{Servicios:1234567890},e:[{id:13,f,c:'Servicios',v:1040000}]};
        setOdometer(38500);
        all();
    }""")
    for width in (320, 375, 402, 430, 1440):
        page.set_viewport_size({"width": width, "height": 780})
        for theme in ("light", "dark"):
            page.emulate_media(color_scheme=theme)
            def go(tab):
                page.locator(f"nav [data-t={tab}]").click()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), (width, theme, tab)
            go("ini")
            card_title = font(page.get_by_role("heading", name="📅 Próximos pagos"))
            metric = font(page.locator("#in"))
            label = font(page.locator("#home-journey-title"))
            secondary = float(font(page.locator("#running-cost-open"))[1][:-2])
            assert abs(secondary - float(metric[1][:-2])*.7)<.11
            go("reg")
            assert font(page.locator("#journey-register > h2")) == card_title
            assert float(font(page.locator("#i_Didi"))[1][:-2]) >= 16
            page.locator("#t-reg [data-work-switch=history]").click()
            income_title = font(page.locator("#histI th").first)
            income_cell = font(page.locator("#histI tbody td").nth(1))
            go("gas")
            page.locator("#t-gas [data-work-switch=history]").click()
            assert font(page.locator("#expense-history > h2")) == card_title
            assert font(page.locator("#hist th").first) == income_title
            assert font(page.locator("#hist tbody td").first)[0:2] == income_cell[0:2]
            go("res")
            assert font(page.locator(".finance-reserve h2")) == card_title
            assert font(page.locator("#finance-overview .num").first) == metric
            assert font(page.locator("#finance-overview .tile > .mute").first) == label
            go("bud")
            assert font(page.locator(".budget-tools h2")) == card_title
            assert font(page.locator("#budget-totals .num").first) == metric
            page.locator("#moto-trigger").click()
            expect(page.locator("#moto-panel")).to_be_visible()
            assert font(page.locator("#t-mot h2").first) == card_title
            title_size = float(card_title[1][:-2])
            subtitle_size = float(font(page.locator(".vehicle-obligation h3").first)[1][:-2])
            caption_size = float(font(page.locator(".vehicle-field dt").first)[1][:-2])
            assert title_size >= subtitle_size > caption_size
            page.locator("#moto-close").click()
            page.locator("#settings-menu > summary").click()
            expect(page.locator("#t-set")).to_be_visible()
            dialog_size = float(font(page.locator("#settings-title"))[1][:-2])
            assert dialog_size > title_size
            page.locator("#settings-close").click()
            p_family = page.evaluate("getComputedStyle(document.body).fontFamily")
            assert p_family == metric[0] == card_title[0] == income_title[0]
        print(f"{width}px: roles matched across sections, tables and panels in both color modes")
    assert not errors, errors
    browser.close()
