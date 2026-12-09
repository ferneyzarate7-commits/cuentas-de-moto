"""Synthetic iPhone / WebKit proof for fixed budget payment history."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]/'public'
host='fixed-history.test'
with sync_playwright() as w:
    b=w.webkit.launch()
    p=b.new_page(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True,
                 color_scheme='dark', timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2027,1,31,17,tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    def route(r):
        u=urlsplit(r.request.url); f=root/(u.path.lstrip('/') or 'index.html')
        if u.hostname!=host or f.parent!=root or not f.is_file(): return r.abort()
        if f.name=='supabase.js':
            return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
        r.fulfill(path=f)
    p.route('**/*',route)
    p.goto('https://'+host+'/')
    p.evaluate("""() => {
        S.b={cat:{Internet:45000, Luz:80000, Agua:50000},e:[{id:11,c:'Internet',v:10000,f:'2026-12-14'},{id:12,c:'Agua',v:5000,f:'2026-12-21'}],
            payDays:{Internet:15,Luz:31},monthlyCat:{},cycles:{Agua:{days:60,start:'2026-12-22'}},paidOutside:[],occurrenceMarks:[]};
        S.ts=new Date('2027-01-31T16:00:00Z').getTime();
        all(); if(!save({requireLocal:true})) throw Error('synthetic initial save');
        window.due=(month,name='Internet')=>nextBudgetPayment(new Date(),month).find(x=>x.name===name)||null;
    }""")
    assert p.evaluate("due('2026-12')")=={'name':'Internet','date':'2026-12-15','amount':35000}
    assert p.evaluate("due('2026-11')") is None
    assert p.evaluate("due('2026-12','Agua')")=={'kind':'cycle','name':'Agua','date':'2026-12-22','amount':45000}
    p.clock.set_fixed_time(datetime(2027,2,1,17,tzinfo=timezone.utc))
    assert p.evaluate("nextBudgetPayment(new Date()).some(x=>x.date==='2026-12-15'&&x.amount===35000)")
    assert p.evaluate("due('2027-02','Luz').date")=='2027-02-28'
    p.evaluate("""() => {
      showTab('bud');
      document.querySelector('#bm').value='2027-02';
      buildBud();
      const i=BK.indexOf('Internet');
      $('ba_'+i).value='65000'; $('bd_'+i).value='20';
      const k=BK.indexOf('Luz'); $('bd_'+k).value='';
      const j=BK.indexOf('Agua'); $('ba_'+j).value='60000'; $('anchor_'+j).value='2027-02-23';
      if(!applyBud())throw Error('budget form did not save');
      if(!save({requireLocal:true}))throw Error('save failed');
    }""")
    assert p.evaluate("due('2026-12')")=={'name':'Internet','date':'2026-12-15','amount':35000}
    assert p.evaluate("due('2027-01')")=={'name':'Internet','date':'2027-01-15','amount':45000}
    assert p.evaluate("due('2027-02')")=={'name':'Internet','date':'2027-02-20','amount':65000}
    assert p.evaluate("due('2027-01','Luz').date")=='2027-01-31'
    assert p.evaluate("due('2027-02','Luz')") is None
    assert p.evaluate("due('2026-12','Agua')")=={'kind':'cycle','name':'Agua','date':'2026-12-22','amount':45000}
    assert p.evaluate("due('2027-02','Agua')")=={'kind':'cycle','name':'Agua','date':'2027-02-23','amount':60000}
    assert p.evaluate("categoryPlan('Internet','2027-01')")==45000
    p.clock.set_fixed_time(datetime(2027,2,25,17,tzinfo=timezone.utc))
    p.evaluate("""() => {
      $('bm').value='2027-02'; buildBud();
      const k=BK.indexOf('Agua'); $('bd_'+k).value='27'; $('ba_'+k).value='70000';
      if(!applyBud())throw Error('change recurrence failed');
      if(!save({requireLocal:true}))throw Error('change recurrence write failed');
    }""")
    assert p.evaluate("nextBudgetPayment(new Date(),'2027-02').filter(x=>x.name==='Agua')")==[
        {'kind':'cycle','name':'Agua','date':'2027-02-23','amount':60000}]
    assert p.evaluate("categoryPlan('Agua','2027-02')")==60000
    assert p.evaluate("due('2027-03','Agua')")=={'name':'Agua','date':'2027-03-27','amount':70000}
    p.clock.set_fixed_time(datetime(2027,5,1,17,tzinfo=timezone.utc))
    assert p.evaluate("nextBudgetPayment(new Date()).some(x=>x.date==='2026-12-15'&&x.amount===35000)")
    assert p.evaluate("nextBudgetPayment(new Date()).some(x=>x.date==='2026-12-22'&&x.amount===45000)")
    p.evaluate("showTab('ini');renderIni();")
    pending=p.locator('input[data-name="Internet"][data-month="2026-12"]')
    if not pending.is_visible():
        p.locator("#ruta-open-agenda").tap()
        overdue=p.locator('.agenda-overdue-card > summary')
        if not pending.is_visible(): overdue.tap()
    p.once('dialog',lambda d:d.dismiss())
    pending.tap()
    assert p.evaluate("due('2026-12')") is None
    assert p.evaluate("S.b.paidOutside.some(x=>x.name==='Internet'&&x.month==='2026-12'&&x.amount===35000)")
    p.evaluate("""()=>{
        const control=document.createElement('button');
        Object.assign(control.dataset,{name:'Internet',month:'2026-12',date:'2026-12-15',amount:'35000'});
        commitPaymentControl(control,false);
    }""")
    assert p.evaluate("due('2026-12')")=={'name':'Internet','date':'2026-12-15','amount':35000}
    p.reload()
    assert p.evaluate("nextBudgetPayment(new Date()).some(x=>x.date==='2026-12-15'&&x.amount===35000)")
    assert p.evaluate("""()=>{const cut={month:'2027-05',available:0};const next=resetSnapshot('activity',S,null,cut);
      return next.b.monthlyDueFrom==='2027-05'&&!next.b.monthlyDueHistory['2026-12']&&
         !resetSnapshot('all',S).b;}""")
    p.evaluate("""()=>{const before=JSON.stringify(S);const bad=JSON.parse(before);bad.b.monthlyDueFrom='0001-01';
       $('imp').value=JSON.stringify(bad);$('impb').click();
       if(JSON.stringify(S)!==before)throw Error('malformed history modified records');}""")
    assert 'mes válido' in p.locator('#backup-import-status').text_content()
    assert not errors,errors
    b.close()
print("PASS: mensual y por ciclo sobreviven; fechas/importes congelados, pago sin duplicar, restauración inválida y reinicio verificados.")
