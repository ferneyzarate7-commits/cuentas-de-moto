"""Keep Inicio and Mi moto in agreement about a vehicle obligation's paid state."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / 'public'
host = 'moto-audit-vehicle.test'
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for width, theme in [(320, 'light'), (390, 'dark')]:
        page = browser.new_page(viewport={'width':width,'height':844}, color_scheme=theme,
                                is_mobile=True, timezone_id='America/Bogota')
        page.set_default_timeout(5000)
        page.clock.set_fixed_time(datetime(2026, 12, 6, 16, tzinfo=timezone.utc))

        def route(request):
            url = urlsplit(request.request.url)
            file = root / (url.path[1:] or 'index.html')
            return request.fulfill(path=file) if url.netloc == host and file.parent == root and file.is_file() else request.abort()

        page.route('**/*', route)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://' + host)
        page.evaluate("""() => {
          S.b.cat={}; S.b.payDays={}; S.b.cycles={}; S.b.e=[]; S.b.paidOutside=[];
          S.mo.placa='ZZZ99Z';
          S.vehicleObligations=[
            {id:'soat-fixture',name:'SOAT',date:'2026-12-04',amount:370000},
            {id:'tax-fixture',name:'Impuesto vehicular',date:'2026-12-08',amount:165000}];
          S.b.occurrenceMarks=[
            {kind:'vehicle',plate:'YYY11Y',id:'soat-fixture',name:'SOAT',date:'2026-12-04',paidAt:'2026-12-03',amount:370000},
            {kind:'vehicle',plate:'ZZZ99Z',id:'soat-fixture',name:'SOAT',date:'2025-12-04',paidAt:'2025-12-03',amount:370000}
          ];
          S.vehicleNotes={SOAT:'Captura ficticia'};
          all();
        }""")
        unpaid = page.locator('#next-payment .payment-week-panel input[data-name="SOAT"]')
        history = page.locator('#next-payment .paid-payments button[data-plate="ZZZ99Z"][data-date="2026-12-04"]')
        soat = page.locator('#obl [data-obligation-id=soat-fixture]')

        page.locator('#moto-trigger').click()
        page.locator('#moto-view-summary .moto-cta [data-moto-action=obligations]').click()
        expect(soat).to_contain_text('Vencida hace 2 días')
        expect(soat.locator('.vehicle-paid-badge')).to_have_count(0)
        expect(page.locator('#obl > div').first).to_have_attribute('data-obligation-id','soat-fixture')
        page.locator('#moto-close').click()

        unpaid.click()
        expect(unpaid).to_have_count(0)
        expect(history).to_be_visible()
        page.locator('#moto-trigger').click()
        page.locator('#moto-view-summary .moto-cta [data-moto-action=obligations]').click()
        expect(soat).not_to_contain_text('Vencida')
        expect(soat).to_contain_text('Vencimiento original · 04/12/26')
        expect(soat.locator('.vehicle-paid-badge')).to_have_text('Pagado · 06/12/26')
        expect(soat.locator('time')).to_have_attribute('datetime','2026-12-06')
        expect(soat.locator('details summary')).to_have_text('Texto de la captura')
        expect(page.locator('#obl > div').first).to_have_attribute('data-obligation-id','tax-fixture')
        assert page.locator('#obl').evaluate('el => el.scrollWidth <= el.clientWidth')
        page.locator('#moto-close').click()

        history.click()
        expect(unpaid).not_to_be_checked()
        expect(history).to_have_count(0)
        page.locator('#moto-trigger').click()
        page.locator('#moto-view-summary .moto-cta [data-moto-action=obligations]').click()
        expect(soat).to_contain_text('Vencida hace 2 días')
        expect(soat.locator('.vehicle-paid-badge')).to_have_count(0)
        page.locator('#moto-close').click()

        page.evaluate("""() => {
          delete S.vehicleObligations;
          S.doc.SOAT='2026-12-04'; S.p27.soat=370000;
          S.b.occurrenceMarks=[{kind:'vehicle',plate:S.mo.placa,name:'SOAT',date:'2026-12-04'}];
          all();
        }""")
        page.locator('#moto-trigger').click()
        page.locator('#moto-view-summary .moto-cta [data-moto-action=obligations]').click()
        badge = page.locator('#obl [data-obligation-id=legacy-soat] .vehicle-paid-badge')
        expect(badge).to_have_text('Pagado')
        expect(badge.locator('time')).to_have_count(0)
        assert not errors, errors
        page.close()
print('PASS: marca y desmarca en Inicio, estado y orden en Mi moto, fecha real opcional, documentos intactos, tema claro y oscuro')
