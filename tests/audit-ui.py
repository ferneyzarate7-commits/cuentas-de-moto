"""Isolated UI checks. Run with Python Playwright and CHROMIUM configured if needed."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
root = Path(__file__).resolve().parents[1]
origin = 'http://audit-local.test'
shots = os.environ.get('MOTO_UI_SCREENSHOTS')
if shots: Path(shots).mkdir(parents=True, exist_ok=True)
exe = os.environ.get('CHROMIUM')
with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 320, 'height': 850}, is_mobile=True, has_touch=True)
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    def route(r):
        if not r.request.url.startswith(origin + '/'): return r.abort()
        filename = urlparse(r.request.url).path[1:] or 'index.html'
        file = root / 'public' / filename
        if file.is_file(): return r.fulfill(path=file)
        return r.fulfill(status=404, body='')
    page.route('**/*', route)
    page.goto(origin)
    if errors: print(errors, flush=True)
    page.evaluate("""() => {
       const f=iso(new Date()); S.d=[{id:11,f,app:'Didi',ing:123502764,com:0,km:0,h:0,day:1}];
       S.k={[f]:{km:195,h:4.5}};
       S.g=[{id:12,f,c:'Gasolina',t:'moto',v:34900}];
       S.b={...S.b,cat:{Servicios:12500000},e:[{id:13,f,c:'Servicios',v:1040000}]};
       setOdometer(38500);
       all();
    }""")
    for width in (320, 375, 402, 1440):
        page.set_viewport_size({'width': width, 'height': 850})
        for tab, title in (('ini','INICIO'),('reg','INGRESOS'),('gas','GASTOS'),('res','FINANZAS'),('bud','PRESUPUESTO')):
            btn = page.locator(f'nav [data-t={tab}]')
            btn.click()
            expect(btn).to_have_attribute('aria-current','page')
            assert page.locator('#ttl').evaluate("(n) => n.getBoundingClientRect().height === 1")
            expect(page.locator('#ttl')).to_have_text(title)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (width,tab)
            if shots and width == 402: page.screenshot(path=Path(shots)/f'402-{tab}.png', animations='disabled')
        page.locator('nav [data-t=reg]').click()
        page.locator('#t-reg [data-work-switch=history]').click()
        expect(page.locator('#journey-register')).to_be_hidden()
        expect(page.locator('#histI')).to_contain_text('$123.502.764')
        assert page.locator('#histI .tbl').evaluate('(n)=>n.clientWidth + 1 >= n.scrollWidth'), width
        menu=page.locator('#histI .journey-row-menu summary').first
        expect(menu).to_be_visible()
        menu.click()
        page.get_by_role('button',name='Editar jornada').click()
        expect(page.locator('#addD')).to_be_visible()
        if shots and width == 402:
            page.locator('#t-reg [data-work-switch=history]').click()
            page.screenshot(path=Path(shots)/'402-historial.png', animations='disabled')
            page.locator('#t-reg [data-work-switch=register]').click()
        page.locator('nav [data-t=gas]').click()
        page.locator('#t-gas [data-work-switch=history]').click()
        expect(page.locator('#expense-register')).to_be_hidden()
        expect(page.locator('#hist')).to_be_visible()
        page.locator('#hist .expense-row-menu summary').first.click()
        page.locator('#row-action-sheet').get_by_role('button', name='Editar gasto').click()
        expect(page.locator('#gv')).to_be_visible()
        page.locator('#cancel-expense').click()
        page.locator('#moto-trigger').click()
        expect(page.get_by_role('dialog', name='Mi moto',exact=True)).to_be_visible()
        expect(page.locator('#moto-trigger')).to_have_attribute('aria-expanded','true')
        if shots and width == 402: page.screenshot(path=Path(shots)/'402-mot.png', animations='disabled')
        expect(page.locator('#moto-view-summary').get_by_role('heading',name='Vencimientos')).to_be_visible()
        page.locator('[data-moto-route=maintenance]').click()
        expect(page.get_by_role('heading',name='Próximos mantenimientos')).to_be_visible()
        page.locator('#moto-close').click()
        expect(page.locator('#moto-panel')).to_be_hidden()
        summary=page.locator('#settings-menu > summary')
        summary.focus()
        page.keyboard.press('Enter')
        dialog=page.locator('#t-set')
        expect(dialog).to_be_visible()
        expect(page.locator('#settings-close')).to_be_focused()
        if shots and width == 402: page.screenshot(path=Path(shots)/'402-set.png', animations='disabled')
        expect(summary).to_have_attribute('aria-expanded','true')
        box=dialog.bounding_box()
        assert box['x']>=0 and box['x']+box['width']<=width+1,(width,box)
        for key in ['Shift+Tab'] + ['Tab']*11:
            page.keyboard.press(key)
            assert page.evaluate("document.querySelector('#settings-dialog').contains(document.activeElement)"),(width,key)
        page.keyboard.press('Escape')
        expect(dialog).to_be_hidden()
        expect(summary).to_be_focused()
        # Scroll bounds and 8-digit budget tile.
        page.locator('nav [data-t=bud]').click()
        assert page.locator('#budget-totals .num').evaluate_all('(els)=>els.every(e=>e.scrollWidth<=e.clientWidth+1)'), width
        print(f'{width}px: navigation, segmented forms/history, large currency, Mi moto, and accessible Ajustes verified')
    assert not errors, errors
    browser.close()
