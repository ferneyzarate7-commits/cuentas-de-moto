"""An explicit future-month amount must override a previously saved budget snapshot."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]/'public'
host='future-budget.test'
with sync_playwright() as w:
    browser=w.webkit.launch()
    p=browser.new_page(viewport={'width':402,'height':874},has_touch=True,is_mobile=True,
                       color_scheme='dark',timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2026,12,11,19,tzinfo=timezone.utc))
    def serve(r):
        u=urlsplit(r.request.url)
        f=root/(u.path.lstrip('/') or 'index.html')
        if u.hostname!=host or not f.is_file() or f.parent!=root: return r.abort()
        if f.name=='supabase.js':
            return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
        r.fulfill(path=f)
    p.route('**/*',serve)
    p.goto('https://'+host)
    p.evaluate("""()=>{
      S.b={cat:{Tarjeta:250000,Arriendo:650000},e:[],payDays:{Tarjeta:10,Arriendo:15},cycles:{},
        monthlyCat:{'2027-01':{Tarjeta:145000},'2027-02':{Tarjeta:252000}},
        monthlyDueFrom:'2026-12',paidOutside:[],occurrenceMarks:[]};
      freezeMonthlyDueHistory(iso(new Date()),'2027-02');
      S.b.planHistory={'2027-01':{Tarjeta:145000,Arriendo:650000}};
      save({requireLocal:true});
      window.otherBudget=JSON.stringify([S.b.monthlyDueHistory['2026-12'],
        S.b.monthlyDueHistory['2027-02'],S.b.planHistory['2027-01'].Arriendo]);
    }""")
    def january():
        p.locator('nav [data-t=bud]').tap()
        p.locator('#bm').fill('2027-01')
        p.locator('#personal-categories > summary').tap()
        return p.locator('[data-name="Tarjeta"]')
    row=january()
    expect(row.locator('summary > b')).to_have_text('$145.000')
    row.locator('summary').tap()
    p.once('dialog',lambda d:d.accept())
    row.get_by_role('button',name='Quitar ajuste de enero de 2027').tap()
    expect(row.locator('summary > b')).to_have_text('$250.000',timeout=2000)
    assert p.evaluate("""()=>monthlyDueTerm('Tarjeta','2027-01').amount===250000 &&
      monthlyDueTerm('Tarjeta','2027-01').date==='2027-01-10' &&
      S.b.monthlyCat['2027-02'].Tarjeta===252000 &&
      monthPlan('2027-01')===900000 &&
      JSON.stringify([S.b.monthlyDueHistory['2026-12'],S.b.monthlyDueHistory['2027-02'],
        S.b.planHistory['2027-01'].Arriendo])===window.otherBudget""")
    row.locator('summary').tap()
    row.locator('select[id^="bv_"]').select_option('month')
    row.locator('input[id^="ba_"]').fill('260000')
    p.locator('#saveB').tap()
    expect(row.locator('summary > b')).to_have_text('$260.000')
    p.reload()
    row=january()
    expect(row.locator('summary > b')).to_have_text('$260.000')
    assert p.evaluate("""()=>monthlyDueTerm('Tarjeta','2027-01').amount===260000 &&
      S.b.cat.Tarjeta===250000 && S.b.monthlyCat['2027-02'].Tarjeta===252000""")
    # A previous version could remove the explicit override yet leave a stale future snapshot.
    p.evaluate("""()=>{delete S.b.monthlyCat['2027-01'];buildBud();renderBud();}""")
    row.locator('summary').tap()
    p.once('dialog',lambda d:d.accept())
    row.get_by_role('button',name='Usar valor habitual en enero de 2027').tap()
    expect(row.locator('summary > b')).to_have_text('$250.000')
    browser.close()
print('PASS: editar y restablecer enero, agenda, recarga y otros meses intactos.')
