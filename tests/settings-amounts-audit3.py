"""Verify pricing and fixed fees on an offline copy, with no real user data."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'public'
ORIGIN = 'https://mi-moto-settings.test'


def local(request):
    url = urlsplit(request.request.url)
    file = ROOT / (url.path[1:] or 'index.html')
    if url.netloc == 'mi-moto-settings.test' and file.parent == ROOT and file.is_file():
        request.fulfill(path=file)
    else:
        request.abort()


with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
    p = browser.new_page(viewport={'width': 320, 'height': 840}, is_mobile=True,
                         has_touch=True, timezone_id='America/Bogota')
    p.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=ORIGIN)
    p.route('**/*', local)
    p.goto(ORIGIN)
    p.locator('#settings-menu > summary').click()
    def open_settings_view(name):
        back=p.locator('#settings-dialog .d-back')
        if back.is_visible(): back.click()
        p.locator(f'[data-settings-route={name}]').click()
    open_settings_view('costos')
    gal = p.locator('#sg')
    save = p.locator('#settings-save-costs')
    before = p.evaluate('JSON.stringify(S.s)')
    for invalid in ('16.50', '16,500', 'doce', '9.99999999999999', '9007199254740992'):
        gal.fill(invalid)
        save.click()
        expect(gal).to_have_value(invalid)
        expect(gal).to_have_attribute('aria-invalid', 'true')
        expect(gal).to_be_focused()
        expect(p.locator('#sg-setting-error')).to_contain_text('16500 o 16.500')
        assert p.evaluate('JSON.stringify(S.s)') == before
    p.evaluate("navigator.clipboard.writeText('16.50')")
    gal.press('Control+a')
    gal.press('Control+v')
    expect(gal).to_have_value('16.50')
    save.click()
    assert p.evaluate('JSON.stringify(S.s)') == before
    for valid in ('16500', '16.500'):
        gal.fill(valid)
        save.click()
        expect(gal).to_have_value('$16.500')
        assert p.evaluate('S.s.galon') == 16500
        expect(p.locator('#sg-setting-error')).to_be_hidden()
    for id, raw in [('sm', '2.55'), ('smeta', '1,500'), ('smeta-max', '2.05'),
                    ('smeta-hour', 'jornada'), ('smeta-hour-max', '20.50')]:
        open_settings_view('costos' if id=='sm' else 'metas')
        save=p.locator('#settings-save-costs' if id=='sm' else '#settings-save-goals')
        field = p.locator('#'+id)
        old_value = field.input_value()
        field.fill(raw)
        save.click()
        expect(field).to_be_focused()
        expect(field).to_have_value(raw)
        expect(field).to_have_attribute('aria-invalid','true')
        field.fill(old_value)
    open_settings_view('apps')
    p.locator('#comis [data-app=Didi] > summary').click()
    save=p.locator('#settings-save-commissions')
    p.locator('#cm_Didi').select_option('fix')
    fee = p.locator('#cp_Didi')
    fee.fill('3.50')
    save.click()
    expect(fee).to_have_value('3.50')
    expect(fee).to_have_attribute('aria-invalid','true')
    assert p.evaluate('S.s.cm?.Didi') != 'fix'
    fee.fill('3.500')
    save.click()
    assert p.evaluate('[S.s.cm.Didi,S.s.cf.Didi]') == ['fix',3500]
    if not fee.is_visible(): p.locator('#comis [data-app=Didi] > summary').click()
    fee.fill('')
    save.click()
    open_settings_view('costos')
    p.locator('#sm').fill('0')
    p.locator('#settings-save-costs').click()
    assert p.evaluate('[S.s.cf.Didi,S.s.mant]') == [0,0]
    open_settings_view('metas')
    p.locator('#smeta').fill('0')
    p.locator('#settings-save-goals').click()
    expect(p.locator('#smeta-setting-error')).to_have_text('El mínimo debe ser mayor que cero.')
    expect(p.locator('#smeta')).to_be_focused()
    assert p.evaluate('rateRanges(S.s)[0]') > 0
    p.reload()
    assert p.evaluate('[S.s.galon,S.s.cf.Didi,S.s.mant]') == [16500,0,0]
    print('PASS: input and clipboard strictness, preserved settings, fee modes, and validation at 320 px.')
