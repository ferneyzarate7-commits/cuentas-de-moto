"""December payments are based on cash dates, and work shifts preserve their values when folded."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

base=Path(__file__).resolve().parents[1]/'public'
host='payments-wallet.test'
with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=b.new_page(viewport={'width':320,'height':874},is_mobile=True,timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2026,12,5,16,tzinfo=timezone.utc))
    def route(r):
        u=urlsplit(r.request.url)
        if u.netloc!=host:return r.abort()
        f=base/(u.path[1:] or 'index.html')
        return r.fulfill(path=f) if f.parent==base and f.exists() else r.fulfill(status=404,body='')
    p.route('**/*',route)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://'+host)
    p.evaluate("""() => {
       S.b.cat={Mercado:200000,Arriendo:300000,Plan:100000,Cuota:50000,Gas:60000,Futuro:100000};
       S.b.payDays={Arriendo:14,Plan:12,Futuro:9,Gas:10};
       S.b.cycles={Cuota:{start:'2026-12-05',days:7}};
       S.b.e=[
          {id:1,f:'2026-12-01',c:'Mercado',v:32500},
          {id:2,f:'2026-12-04',c:'Arriendo',v:50000,budgetMonth:'2027-01'},
          {id:3,f:'2026-12-03',c:'Plan',v:100000,budgetMonth:'2026-12',d:'Pago programado'},
          {id:4,f:'2026-11-30',c:'Gas',v:60000,budgetMonth:'2026-12'},
          {id:5,f:'2026-12-20',c:'Futuro',v:30000},
          {id:6,f:'2026-12-05',c:'Cuota',v:50000,budgetMonth:'2026-12',d:'Pago programado'}
       ];
       S.b.paidOutside=[{name:'Plan',month:'2026-12'},{name:'Mercado',month:'2026-12',amount:5000,paidAt:'2026-12-02'}];
       S.b.occurrenceMarks=[{kind:'cycle',name:'Cuota',date:'2026-12-05',expenseId:6,paidAt:'2026-12-05',amount:50000}];
       S.vehicleObligations=[{id:'vehicle-paid',name:'Seguro',date:'2027-01-03',amount:75000}];
       S.b.occurrenceMarks.push({kind:'vehicle',name:'Seguro',id:'vehicle-paid',plate:S.mo.placa||'',date:'2027-01-03',paidAt:'2026-12-04',amount:75000});
       S.k={'2026-12-05':{km:50,h:4.5,shifts:[['08:00','12:30']]}};
       all(); loadDay();
    }""")
    paid=p.locator('.paid-payments')
    expect(paid.locator(':scope > summary')).to_contain_text('$275.000')
    expect(paid.get_by_text('Mercado',exact=True)).to_have_count(0)
    assert p.evaluate("S.b.e.find(e=>e.c==='Mercado').v")==32500
    expect(paid.get_by_text('Plan',exact=True)).to_have_count(1)
    expect(paid.get_by_text('Cuota',exact=True)).to_have_count(1)
    expect(paid.get_by_text('Seguro',exact=True)).to_have_count(1)
    expect(paid.get_by_text('Futuro',exact=True)).to_have_count(0)
    expect(paid.locator('.paid-month-archive').get_by_text('Gas',exact=True)).to_have_count(1)
    expect(paid.locator(':scope > .paid-week-group:not(.paid-month-archive)').get_by_text('Gas',exact=True)).to_have_count(0)
    assert p.evaluate("nextBudgetPayment(new Date()).find(p=>p.name==='Cuota'&&p.date==='2026-12-12').amount") == 50000
    p.evaluate("""() => { const input=[...document.querySelectorAll('.payment-week-content input')].find(x=>x.dataset.name==='Arriendo'&&x.dataset.month==='2026-12'); input.closest('details').open=true; }""")
    p.once('dialog',lambda d:d.accept())
    p.locator('.payment-week-content input[data-name="Arriendo"][data-month="2026-12"]').click()
    expect(paid.locator(':scope > summary')).to_contain_text('$575.000')
    assert p.evaluate("S.b.paidOutside.find(x=>x.name==='Arriendo').paidAt")=='2026-12-05'
    assert p.evaluate("S.b.e.filter(x=>x.c==='Arriendo'&&x.f==='2026-12-05').length")==1
    week=paid.locator(':scope > .paid-week-group:not(.paid-month-archive)')
    week.locator(':scope > summary').click()
    paid.get_by_role('checkbox',name='Devolver a pendiente: Arriendo').click()
    expect(paid.locator(':scope > summary')).to_contain_text('$575.000')
    assert p.evaluate("S.b.e.filter(x=>x.c==='Arriendo'&&x.f==='2026-12-05').length")==1
    p.locator('nav [data-t=reg]').click()
    expect(p.locator('#shift-options')).to_be_hidden()
    expect(p.locator('#h')).to_have_value('4,5')
    p.locator('#shift-toggle').click()
    expect(p.locator('#shift-fields')).to_be_visible()
    expect(p.locator('#shift-start-1')).to_have_value('08:00')
    p.locator('#shift-toggle').click()
    expect(p.locator('#shift-options')).to_be_hidden()
    p.locator('#addD').click()
    assert p.evaluate("JSON.stringify(S.k['2026-12-05'].shifts)")=='[["08:00","12:30"]]'
    expect(p.locator('#shift-options')).to_be_hidden()
    assert not errors,errors
    print("PASS: solo pagos fijos del presupuesto por fecha real, abonos, mes siguiente, marcas sin duplicados, y turnos guardados al plegar")
    b.close()
