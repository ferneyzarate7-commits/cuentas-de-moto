"""F4, F6 and V4: synthetic iPhone/WebKit smoke through the app entry point."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'public'
host = 'budget-scope.test'

with sync_playwright() as w:
    b = w.webkit.launch()
    p = b.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True,
                   color_scheme='dark', timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2027, 1, 10, 15, tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    errors = []
    p.on('pageerror', lambda error: errors.append(str(error)))

    def route(r):
        u=urlsplit(r.request.url)
        f=root/(u.path.lstrip('/') or 'index.html')
        if u.hostname != host or f.parent != root or not f.is_file(): return r.abort()
        if f.name == 'supabase.js':
            return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
        return r.fulfill(path=f)
    p.route('**/*', route)
    p.goto('https://'+host+'/')
    p.evaluate('''() => {
      S.b={cat:{Arriendo:250000},e:[{id:21,c:'Arriendo',v:10000,f:'2026-12-14'}],
        payDays:{Arriendo:15},cycles:{},monthlyCat:{'2026-12':{Arriendo:150000},'2027-01':{Arriendo:144864},'2027-02':{Arriendo:148000}},
        monthlyDueFrom:'2026-12',paidOutside:[],occurrenceMarks:[]};
      save({requireLocal:true});
      showTab('bud'); buildBud();renderBud();$("personal-categories").open=true;
    }''')

    def fields():
        row = p.locator('[data-name="Arriendo"]')
        row.locator('summary').tap()
        return row, row.locator('select[id^="bv_"]'), row.locator('input[id^="ba_"]'), row.locator('select[id^="bd_"]')

    row, mode, amount, frequency = fields()
    assert 'AJUSTE DE ENERO' in row.locator('summary').inner_text(),row.locator('summary').inner_text()
    assert row.locator('summary > b').inner_text()=='$144.864'
    assert 'HABITUAL: $250.000' in row.locator('summary').inner_text()
    mode.select_option('base')
    assert amount.input_value() == '$250.000'
    p.locator('#saveB').tap()
    assert p.evaluate("S.b.cat.Arriendo") == 250000
    assert p.evaluate("S.b.monthlyCat['2027-01'].Arriendo") == 144864

    row, mode, amount, frequency = fields()
    changes=[]
    frequency.select_option('20')
    def dismiss_dialog(dialog):
        changes.append(dialog.message)
        dialog.dismiss()
    p.once('dialog', dismiss_dialog)
    p.locator('#saveB').tap()
    assert 'frecuencia habitual' in changes[-1] and 'No es un ajuste de un solo mes' in changes[-1], changes
    assert p.evaluate("S.b.payDays.Arriendo") == 15
    assert p.evaluate("S.b.monthlyCat['2027-01'].Arriendo") == 144864
    p.once('dialog', lambda d:d.accept())
    p.locator('#saveB').tap()
    assert p.evaluate("S.b.payDays.Arriendo") == 20
    assert p.evaluate("monthlyDueTerm('Arriendo','2026-12').date") == '2026-12-15'
    assert p.evaluate("monthlyDueTerm('Arriendo','2027-01').date") == '2027-01-20'
    assert p.evaluate("monthlyDueTerm('Arriendo','2027-02').date") == '2027-02-20'

    row, _, _, _ = fields()
    button=row.get_by_role('button',name='Quitar ajuste de enero de 2027')
    p.once('dialog', dismiss_dialog)
    button.tap()
    assert '$250.000' in changes[-1] and '$144.864' in changes[-1], changes
    assert p.evaluate("S.b.monthlyCat['2027-01'].Arriendo") == 144864
    p.once('dialog', lambda d:d.accept())
    button.tap()
    assert p.evaluate("S.b.cat.Arriendo") == 250000
    assert not p.evaluate("Object.hasOwn(S.b.monthlyCat,'2027-01')")
    assert p.evaluate("S.b.monthlyCat['2027-02'].Arriendo") == 148000
    assert p.evaluate("S.b.monthlyCat['2026-12'].Arriendo") == 150000
    assert p.evaluate("categoryPlan('Arriendo','2027-01')") == 250000
    assert p.locator('[data-name="Arriendo"] summary > b').inner_text()=='$250.000'
    assert not p.locator('[data-name="Arriendo"] .budget-adjustment-label').count()

    p.evaluate("() => {$('bm').value='2026-12';$('bm').dispatchEvent(new Event('change',{bubbles:true}));}")
    row, _, _, _ = fields()
    p.once('dialog', lambda d:d.accept())
    row.get_by_role('button',name='Quitar ajuste de diciembre de 2026').tap()
    assert p.evaluate("categoryPlan('Arriendo','2026-12')") == 150000
    assert p.evaluate("monthlyDueTerm('Arriendo','2026-12').amount") == 150000
    assert p.evaluate("S.b.e[0].v") == 10000

    p.evaluate("() => {$('bm').value='2027-03';$('bm').dispatchEvent(new Event('change',{bubbles:true}));}")
    row, mode, amount, frequency = fields()
    mode.select_option('month')
    amount.fill('145000')
    p.locator('#saveB').tap()
    assert not p.evaluate("S.b.monthlyDueHistory['2027-02']?.closed===true")
    assert p.evaluate("S.b.monthlyCat['2027-03'].Arriendo") == 145000
    assert p.evaluate("S.b.cat.Arriendo") == 250000
    p.reload()
    assert p.evaluate("S.b.monthlyCat['2027-03'].Arriendo") == 145000
    assert p.evaluate("monthlyDueTerm('Arriendo','2026-12').amount") == 150000
    assert p.evaluate("S.b.payDays.Arriendo") == 20
    p.evaluate("() => {showTab('bud');$('bm').value='2027-03';$('bm').dispatchEvent(new Event('change',{bubbles:true}));$('personal-categories').open=true;}")
    row, _, _, frequency = fields()
    frequency.select_option('24')
    def accept_dialog(dialog):
        changes.append(dialog.message)
        dialog.accept()
    p.once('dialog', accept_dialog)
    p.locator('#saveB').tap()
    assert 'marzo de 2027' in changes[-1]
    assert p.evaluate("monthlyDueTerm('Arriendo','2027-02').date") == '2027-02-20'
    assert p.evaluate("monthlyDueTerm('Arriendo','2027-03').date") == '2027-03-24'
    assert p.evaluate("monthlyDueTerm('Arriendo','2027-04').date") == '2027-04-24'
    assert p.evaluate("S.b.monthlyCat['2027-03'].Arriendo") == 145000
    assert not errors,errors
    b.close()
print("PASS: F4 frecuencia habitual explícita, F6 quitar ajuste sin tocar otros meses, V4 valores diferenciados y recarga.")
