"""Check iPhone numeric keyboard hints and legacy signed balance compatibility."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / 'public'
host = 'wallet-sign-audit.test'


def route(request):
    url = urlsplit(request.request.url)
    file = root / (url.path[1:] or 'index.html')
    if url.netloc == host and file.parent == root and file.is_file():
        if file.name == 'supabase.js':
            return request.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
        request.fulfill(path=file)
    else:
        request.abort()


with sync_playwright() as w:
    engine = os.environ.get('MOTO_ENGINE', 'chromium')
    b = w.webkit.launch() if engine == 'webkit' else w.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    p = b.new_page(viewport={'width': 320, 'height': 840}, is_mobile=True, has_touch=True,
                   timezone_id='America/Bogota')
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    p.clock.set_fixed_time(datetime(2026, 12, 6, 17, tzinfo=timezone.utc))
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('**/*', route)
    p.goto('http://' + host)
    p.locator('#wallet-toggle').click()
    details = p.locator('#wallet-editor')
    details.locator('summary').click()
    amount = p.locator('#wallet-amount')
    expect(amount).to_have_attribute('inputmode', 'numeric')
    expect(p.locator('#opening-amount')).to_have_attribute('inputmode', 'numeric')
    expect(p.locator('#wallet-amount-sign')).to_have_count(0)
    save = p.get_by_role('button', name='Guardar saldo', exact=True)
    amount.fill('25.50')
    expect(amount).to_have_value('25.50')
    save.click()
    assert 'pesos enteros' in amount.evaluate('(e) => e.validationMessage')
    assert not p.evaluate('walletAccounts().length')
    amount.fill('-25000')
    save.click()
    assert 'sin valores negativos' in amount.evaluate('(e) => e.validationMessage')
    assert not p.evaluate('walletAccounts().length')
    # A legacy negative balance remains visible until the owner replaces it.
    p.evaluate("()=>{S.wallets=[{name:'Efectivo',balance:-25000}];save({requireLocal:true});renderIni();}")
    details.locator('summary').click()
    expect(details).not_to_have_attribute('open', '')
    cash = p.get_by_role('textbox', name='Efectivo', exact=True)
    expect(cash).to_have_value('-$25.000')
    expect(p.locator('#wallet-summary .wallet-metric b').nth(1)).to_have_text('-$25.000')
    expect(cash).to_have_attribute('inputmode', 'numeric')
    for raw, formatted in [
        ('25.50','-$25.000'), ('−$25.000','-$25.000'), ('+0','$0'), ('25.000','$25.000'),
    ]:
        cash.fill(raw)
        cash.press('Enter')
        expect(cash).to_have_value(formatted)
    for name, raw in [('Nequi','0'), ('BBVA','25.000')]:
        details.locator('summary').click()
        p.locator('#wallet-source').select_option(name)
        amount.fill(raw)
        save.click()
    # Sample all cards in the same layout frame while the mobile page may be settling.
    coords = p.locator('.wallet-account').evaluate_all("(cards) => cards.map(card => card.getBoundingClientRect().toJSON())")
    assert len(coords) == 3
    assert len({card['y'] for card in coords}) == 1
    assert len({card['x'] for card in coords}) == 3
    assert not p.evaluate('document.documentElement.scrollWidth > innerWidth')
    expect(p.locator('#wallet-summary .wallet-metric b').nth(1)).to_have_text('$50.000')
    opening = p.locator('#opening-editor')
    opening.locator('summary').click()
    p.locator('#opening-amount').fill('1500000')
    p.locator('#opening-form button').first.click()
    assert p.evaluate("openingBalance('2026-12')") == 1500000
    p.reload()
    assert p.evaluate("openingBalance('2026-12')") == 1500000
    p.locator('#wallet-toggle').click()
    expect(cash).to_have_value('$25.000')
    expect(p.get_by_role('textbox', name='Nequi', exact=True)).to_have_value('$0')
    expect(p.get_by_role('textbox', name='BBVA', exact=True)).to_have_value('$25.000')
    expect(p.locator('#wallet-summary .wallet-metric b').nth(1)).to_have_text('$50.000')
    assert not errors, errors
    print(engine, 'PASS: numeric hints, positive/zero and legacy signed balances, group of three, starting balance and reload.')
