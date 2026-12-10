"""Audit 02 integration tests. All app data and storage failures are synthetic."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/'public'
host='moto-audit2-forms.test'
with sync_playwright() as w:
    browser=w.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,timezone_id='America/Bogota')
    page.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
    def route(r):
        u=urlsplit(r.request.url)
        fp=root/(u.path[1:] or 'index.html')
        return r.fulfill(path=fp) if u.netloc==host and fp.parent==root and fp.is_file() else r.abort()
    page.route('**/*',route)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://'+host)
    page.evaluate("""() => {
      S.wallets=[{name:'Nequi',balance:100000}];
      all(); save(); resetUndoBaseline();
    }""")
    amount=page.locator('#gv')
    add=page.locator('#addG')
    page.locator('#quick-expense').click()
    page.locator('#expense-wallet').select_option('nequi')
    page.locator('#expense-note').fill('Borrador de prueba')
    for value in ('25.50','2,550','12a','$','1.00.000'):
        amount.fill(value)
        add.click()
        expect(amount).to_have_value(value)
        expect(page.locator('#expense-amount-error')).to_be_visible()
        assert page.evaluate('S.g.length')==0
    amount.fill('')
    page.keyboard.insert_text('25.50')
    expect(amount).to_have_value('25.50')
    expect(add).to_have_text('Guardar gasto')
    page.evaluate("""()=>{window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};}""")
    f=page.locator('#gf')
    f.fill('2026-12-04')
    amount.fill('2.550')
    add.click()
    expect(page.locator('#expense-storage-error')).to_be_visible()
    expect(add).to_have_text('Reintentar guardado')
    expect(f).to_have_value('2026-12-04')
    expect(amount).to_have_value('$2.550')
    expect(page.locator('#expense-note')).to_have_value('Borrador de prueba')
    assert page.evaluate('[S.g.length,S.wallets[0].balance,dirty,!!undoSnapshot]')==[0,100000,False,False]
    add.click()
    assert page.evaluate('[S.g.length,S.wallets[0].balance]')==[0,100000]
    page.evaluate('()=>{Storage.prototype.setItem=window.realSet}')
    add.click()
    expect(page.locator('#expense-storage-error')).to_be_hidden()
    expect(add).to_have_text('Guardar gasto')
    expect(amount).to_have_value('')
    assert page.evaluate('[S.g.length,S.g[0].v,S.wallets[0].balance]')==[1,2550,97450]
    page.reload()
    assert page.evaluate('[S.g.length,S.g[0].v,S.wallets[0].balance]')==[1,2550,97450]

    # Undo a newly saved expense without resetting the independently edited journey.
    page.locator('#quick-expense').click()
    amount.fill('2550')
    add.click()
    assert page.evaluate('S.g.length')==2
    page.locator('nav [data-t=reg]').click()
    didi=page.locator('#i_Didi')
    bonus=page.locator('#bonus-amount')
    didi.fill('120000')
    page.locator('#km').fill('55')
    page.locator('#h').fill('4,5')
    didi.focus()
    page.locator('[data-bonus-kind="daily"]').click()
    bonus.fill('25.50')
    page.locator('#bonus-done').click()
    expect(page.locator('#bonus-error')).to_be_visible()
    page.locator('nav [data-t=ini]').click()
    page.locator('#undo-last-change').click()
    assert page.evaluate('[S.g.length,S.wallets[0].balance]')==[1,97450]
    page.locator('nav [data-t=reg]').click()
    expect(didi).to_have_value('$120.000')
    expect(bonus).to_have_value('25.50')
    expect(page.locator('#km')).to_have_value('55')
    expect(page.locator('#h')).to_have_value('4,5')
    expect(page.locator('#bonus-error')).to_be_visible()
    page.locator('#addD').click()
    assert page.evaluate('S.d.length')==0
    bonus.fill('2.550')
    page.locator('#bonus-done').click()
    didi.fill('2,550')
    page.locator('#addD').click()
    expect(didi).to_have_attribute('aria-invalid','true')
    assert page.evaluate('S.d.length')==0
    didi.fill('2550')
    page.locator('#addD').click()
    assert page.evaluate('[S.d[0].ing,S.d[0].appBonuses[0].amount]')==[5100,2550]
    assert not errors, errors
    print('PASS: exact COP parsing, persistent retry with single balance debit, and independent journey draft against undo')
