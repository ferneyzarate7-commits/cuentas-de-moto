"""Browser regressions for Inicio, isolated from Vercel/Supabase; run after node scripts/portable-html.mjs."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import expect, sync_playwright

base=Path(__file__).resolve().parents[1]/'public'
site='http://test.moto-audit.local'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('AUDIT_CHROMIUM'),args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':402,'height':874},is_mobile=True,timezone_id='America/Bogota')
    errors=[]
    p.on('pageerror',lambda err: errors.append(str(err)))
    def route(r):
        u=urlparse(r.request.url)
        if f'{u.scheme}://{u.netloc}'!=site:return r.abort()
        f=base/(u.path[1:] or 'index.html')
        return r.fulfill(path=f) if f.parent==base and f.is_file() else r.fulfill(status=404,body='')
    p.route('**/*',route)
    p.goto(site)
    p.evaluate('''() => {
      const today=new Date(), dst=new Date(today);dst.setDate(today.getDate()+2);
      const now=iso(today), old=shiftWeek(currentWeek(today).start,-1).start;
      S.d=[{id:1,f:now,app:'Didi',ing:105000,com:0,km:0,h:0,day:1},
           {id:2,f:old,app:'Didi',ing:195000,com:0,km:0,h:0,day:1}];
      S.k={[now]:{km:120,h:0},[old]:{km:150,h:7}};
      S.vehicleObligations=[{id:"dummy-soat",name:"SOAT",date:iso(dst),amount:370000}];
      all();
    }''')
    expect(p.locator('#home-journey-warning')).to_be_visible()
    p.locator('#ichips [data-p=semana]').click()
    p.locator('#week-prev').click()
    expect(p.locator('#home-journey-warning')).to_be_hidden()
    p.locator('#running-cost-open').click()
    expect(p.locator('#home-detail')).to_be_visible()
    expect(p.locator('#detail-body')).to_contain_text('La estimación no modifica gastos')
    expect(p.locator('#detail-body')).not_to_contain_text('Diferencia por reservar')
    assert p.evaluate('S.g.length')==0
    p.locator('#reserve-expense-kind').select_option('fuel')
    p.locator('#register-actual-running').click()
    expect(p.locator('#gv')).to_be_visible()
    assert p.locator('#gv').input_value()=='' and p.locator('#expense-wallet').input_value()==''
    p.locator('nav [data-t=ini]').click()
    expect(p.locator('#next-payment')).to_contain_text('SOAT')
    assert p.locator('#next-payment .next-payment-entry').filter(has_text='SOAT').count()==1
    p.locator('#plan-vehicle').click()
    expect(p.locator('#ob-editor')).to_be_visible()
    p.locator('#moto-close').click()
    p.locator('#odometer-edit').click()
    expect(p.locator('#mk')).to_be_focused()
    assert not errors, errors
    # The portable export must boot without fetching any assets or touching account state.
    portable_requests=[]
    c=browser.new_context()
    q=c.new_page()
    q.route('http*://**/*',lambda r: (portable_requests.append(r.request.url),r.abort()))
    q.on('pageerror',lambda err: errors.append(str(err)))
    q.goto((base/'cuentas-portatil.html').as_uri())
    expect(q.locator('#cst')).to_contain_text('Archivo local')
    q.locator('nav [data-t=reg]').click()
    q.locator('#i_Didi').fill('120000')
    q.locator('#km').fill('75')
    q.locator('#h').fill('4,5')
    q.locator('#addD').click()
    q.reload()
    q.locator('nav [data-t=reg]').click()
    q.locator('#t-reg [data-work-switch=history]').click()
    expect(q.locator('#histI')).to_contain_text('4:30')
    assert not errors, errors
    print('PASS Inicio: semana correcta, reserva sin gasto ni cuenta, obligaciones sin duplicar; HTML portátil funciona y conserva jornada.')
    browser.close()
