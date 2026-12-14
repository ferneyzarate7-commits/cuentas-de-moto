"""Checks both independent sides of monthly export, the preview and global movements."""
import csv
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / 'public'
host = 'monthly-report-audit.test'

def route(request):
    u = urlsplit(request.request.url)
    f = root / (u.path[1:] or 'index.html')
    if u.netloc == host and f.parent == root and f.is_file():
        request.fulfill(path=f)
    else:
        request.abort()

with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=os.environ['CHROMIUM'])
    for width in (320, 390, 430):
        page = browser.new_page(viewport={'width':width, 'height':844}, is_mobile=True,
                                timezone_id='America/Bogota', accept_downloads=True)
        page.clock.set_fixed_time(datetime(2026, 12, 6, 16, tzinfo=timezone.utc))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.route('**/*', route)
        page.goto('http://' + host)
        page.evaluate("""()=>{
          S.d=[{id:900,f:'2026-12-03',app:'Didi',ing:100000,com:0,day:1}];
          S.openingBalances={'2026-12':0};
          S.b.cat={'Arriendo':80000};
          S.b.e=[
            {id:931,f:'2026-11-30',c:'Arriendo',v:40000,budgetMonth:'2026-12',n:'Pagado en noviembre'},
            {id:932,f:'2026-12-03',c:'Arriendo',v:10000,budgetMonth:'2027-01',n:'Pagado en diciembre'},
            {id:933,f:'2026-12-20',c:'Arriendo',v:5000,n:'Diciembre futuro'},
            {id:934,f:'2027-01-05',c:'Arriendo',v:2000,n:'Enero futuro'}
          ];
          all();
        }""")
        page.locator('nav [data-t=bud]').click()
        preview = page.locator('#monthly-report-preview')
        expect(preview).to_contain_text('Caja$10.000')
        expect(preview).to_contain_text('Presupuesto$40.000')
        expect(page.locator('#monthly-report')).to_have_text('Descargar CSV')
        expect(page.locator('#monthly-report')).to_have_attribute('aria-label','Descargar reporte CSV de diciembre de 2026')
        assert page.locator('#monthly-report').bounding_box()['height'] >= 44
        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
        with page.expect_download() as d:
            page.locator('#monthly-report').click()
        assert d.value.suggested_filename == 'cuentas-moto-2026-12.csv'
        with d.value.path().open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        split = rows.index(['Presupuesto por mes asignado', '2026-12'])
        assert ['Caja por fecha de pago', '2026-12'] in rows[:split]
        cash = {r[0]: r[1] for r in rows[:split] if len(r) == 2}
        budget = {r[0]: r[1] for r in rows[split:] if len(r) == 2}
        assert cash['Neto de moto con gastos registrados'] == '100000'
        assert cash['Gastos personales pagados en el mes'] == '10000'
        assert cash['Movimiento neto registrado'] == cash['Saldo a partir de movimientos registrados'] == '90000'
        assert budget['Gastos personales aplicados al presupuesto'] == '40000'
        assert budget['Saldo de presupuesto sin gasto registrado'] == '40000'
        assert budget['Vencimientos por pagar del presupuesto'] == '0'
        cash_personal = [(r[0], r[1], r[4]) for r in rows[:split] if len(r) == 11 and r[2] == 'Gasto personal']
        budget_personal = [(r[0], r[1], r[4]) for r in rows[split:] if len(r) == 11 and r[2] == 'Gasto personal']
        assert cash_personal == [('2026-12-03','Registrado','Pagado en diciembre'),('2026-12-20','Programado','Diciembre futuro')]
        assert budget_personal == [('2026-11-30','Registrado','Pagado en noviembre'),('2026-12-20','Programado','Diciembre futuro')]
        assert page.evaluate("buildMovementRows().filter(r=>r[2]==='Gasto personal').map(r=>r[4])") == [
            'Pagado en noviembre','Pagado en diciembre','Diciembre futuro','Enero futuro'
        ]
        page.locator('#bm').fill('2027-01')
        expect(preview).to_contain_text('Caja$0')
        expect(preview).to_contain_text('Presupuesto$10.000')
        assert not errors, errors
        page.close()
    print('PASS: reporte descargado separa caja y presupuesto, programados, vista y CSV global (320/390/430).')
