"""Verify vehicle priority, civil dates, and balance-save status without accessing cloud records."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/'public'
host='moto-audit-home.test'
with sync_playwright() as w:
    browser=w.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=browser.new_page(viewport={'width':320,'height':840},is_mobile=True,timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
    def route(r):
        u=urlsplit(r.request.url)
        fp=root/(u.path[1:] or 'index.html')
        return r.fulfill(path=fp) if u.netloc==host and fp.parent==root and fp.is_file() else r.abort()
    p.route('**/*',route)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://'+host)
    p.evaluate("""() => {
      S.b.cat={};S.b.payDays={};S.b.cycles={};
      S.m=[{c:'Por kilometraje',f:'2026-12-01',km:31000,int:9000,v:15000},{c:'Revisión vencida',f:'2026-10-31',km:28000,mes:1,v:20000}];
      S.vehicleObligations=[{id:'late',name:'Factura lejano',date:'2027-01-10',amount:100000},{id:'soon',name:'Factura próxima',date:'2026-12-10',amount:100000}];
      setOdometer(32500);S.wallets=[{name:'Efectivo',balance:10000}];all();
    }""")
    assert p.evaluate("maintenanceDueDate('2026-10-31',1)")=='2026-11-30'
    assert p.evaluate("maintenanceDueDate('2024-01-31',1)")=='2024-02-29'
    assert p.evaluate("nextM()[0].c")=='Revisión vencida'
    assert p.locator('#next-payment .payment-week-panel:not(.payment-more-weeks)').count()==4
    p.locator('#moto-trigger').click()
    expect(p.locator('#moto-view-profile')).to_be_hidden()
    p.locator('.moto-cta [data-moto-action=obligations]').click()
    expect(p.locator('#obl > div').first).to_contain_text('Factura próxima')
    expect(p.locator('#obl > div').first).to_contain_text('Faltan 4 días')
    p.locator('#moto-close').click()
    p.locator('#odometer-edit').click()
    expect(p.locator('#mk')).to_be_focused()
    p.locator('#moto-close').click()
    p.locator('#wallet-toggle').click()
    amount=p.get_by_role('textbox',name='Efectivo',exact=True)
    amount.fill('12000');amount.press('Enter')
    expect(p.locator('#wallet-save-status')).to_contain_text('guardado en este dispositivo')
    p.evaluate("""() => statusText('Cambios pendientes de sincronizar…')""")
    expect(p.locator('#wallet-save-status')).to_contain_text('Pendiente de sincronizar')
    p.evaluate("""() => statusText('✓ Sincronizado con tu cuenta')""")
    expect(p.locator('#wallet-save-status')).to_contain_text('Saldo sincronizado')
    assert not errors,errors
    print("PASS: cuatro semanas, ficha plegada, vencimientos ordenados, fecha civil y estados de guardado")
