"""Mi Moto 1.07: budget drafts, money/report layout and fixed commission regression."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/'public'
host='finance107.test'
def route(r):
    u=urlsplit(r.request.url)
    f=root/(u.path.lstrip('/') or 'index.html')
    if u.hostname!=host or not f.is_file() or not f.is_relative_to(root):
        return r.abort()
    if f.name=='supabase.js':
        return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
    return r.fulfill(path=f)
with sync_playwright() as w:
    browser=w.webkit.launch()
    for width, color in [(320,'dark'),(402,'dark'),(402,'light')]:
        p=browser.new_page(viewport={'width':width,'height':844},has_touch=True,is_mobile=True,
                           color_scheme=color,timezone_id='America/Bogota')
        p.clock.set_fixed_time(datetime(2027,1,10,15,tzinfo=timezone.utc))
        p.route('**/*',route)
        errors=[]
        p.on('pageerror', lambda err: errors.append(str(err)))
        p.goto('https://'+host)
        p.evaluate("""()=>{
          S.b={cat:{Arriendo:250000,Servicios:75000},e:[],payDays:{Arriendo:15,Servicios:12},cycles:{},
            monthlyCat:{'2027-01':{Arriendo:144864},'2027-02':{Arriendo:148000}},
            monthlyDueFrom:'2026-12',paidOutside:[],occurrenceMarks:[]};
          S.s.cm={Didi:'fix'}; S.s.cf={Didi:4000}; S.s.com={Picap:15};
          window.mixedRows=[
            {id:21,f:'2027-01-10',app:'Didi',ing:50000,com:4000,comPolicy:{mode:'fix',value:4000},day:1},
            {id:22,f:'2027-01-10',app:'Didi',ing:30000,com:null,day:1}];
          S.d=structuredClone(mixedRows);
          save({requireLocal:true});
          all();showTab('bud');buildBud();renderBud();$('personal-categories').open=true;
        }""")
        def item(name):return p.locator('#bcat details[data-name="'+name+'"]')
        def mode(r):return r.locator('select[id^=bv_]')
        def amount(r):return r.locator('input[id^=ba_]')
        def change_month(month):
            p.locator('#bm').fill(month)
            p.locator('#bm').dispatch_event('change')
        services=item('Servicios')
        services.locator('summary').tap()
        amount(services).fill('83000')
        mode(services).select_option('month')
        amount(services).fill('84000')
        change_month('2027-02')
        change_month('2027-01')
        assert mode(services).input_value()=='month'
        assert amount(services).input_value().replace('.', '').replace('$', '')=='84000'
        assert p.evaluate('S.b.cat.Servicios===75000 && !S.b.monthlyCat["2027-01"].Servicios')
        expect(p.locator('#budget-draft-status')).to_be_visible()
        arriendo=item('Arriendo')
        arriendo.locator('summary').tap()
        p.once('dialog',lambda d:d.accept())
        arriendo.get_by_role('button',name='Quitar ajuste de enero de 2027').tap()
        expect(arriendo.locator('summary > b')).to_have_text('$250.000')
        assert amount(services).input_value().replace('.', '').replace('$', '')=='84000'
        mode(services).select_option('base')
        assert amount(services).input_value().replace('.', '').replace('$', '')=='83000'
        assert p.evaluate('S.b.cat.Servicios===75000 && S.b.monthlyCat["2027-02"].Arriendo===148000')
        p.locator('#saveB').tap()
        assert p.evaluate('S.b.cat.Servicios===83000')
        mode(services).select_option('month')
        assert amount(services).input_value().replace('.', '').replace('$', '')=='84000'
        expect(p.locator('#monthly-report-preview .report-basis')).to_have_count(2)
        for selector in ['#monthly-report-preview','.budget-scope-context','.budget-amount-scope .row']:
            assert p.locator(selector).first.evaluate('''x=>{
              const [a,b]=x.children, ra=a.getBoundingClientRect(), rb=b.getBoundingClientRect();
              return Math.abs(ra.width-rb.width)<2 && Math.abs(ra.top-rb.top)<2 &&
                ra.right<=rb.left && rb.right<=x.getBoundingClientRect().right+1;
            }'''),selector
        assert p.evaluate("""()=>{
          const [fixed,legacy]=mixedRows;
          const run=rows=>resolvedCommissions(rows).map(row=>row.amount);
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
          return same(run([fixed,legacy]),[4000,0]) && same(run([legacy,fixed]),[0,4000]) &&
            same(run([{...fixed,com:0},legacy]),[0,4000]) &&
            same(run([{...fixed,comPolicy:undefined},legacy]),[4000,4000]) &&
            same(run([fixed,{...legacy,f:'2027-01-09'}]),[4000,4000]) &&
            same(run([fixed,{...legacy,app:'Picap'}]),[4000,4500]) &&
            same(run([legacy,{...legacy,id:99}]),[4000,0]);
        }""")
        if width==402 and color=='dark':
            p.locator("summary.settings-trigger").tap()
            p.locator("[data-settings-route=apps]").tap()
            p.locator("#settings-save-commissions").tap()
            p.locator("#settings-close").tap()
            assert p.evaluate("""S.d[0].com===4000 && S.d[1].com===0 &&
              JSON.stringify(S.d[0])===JSON.stringify(mixedRows[0])""")
            p.evaluate("""()=>{S.d=structuredClone(mixedRows).reverse();save({requireLocal:true});showTab('reg');loadDay();}""")
            p.locator('#km').fill('80')
            p.locator('#addD').tap()
            assert p.evaluate('S.d.length===1 && S.d[0].com===4000 && S.d[0].ing===80000 && S.k["2027-01-10"].km===80'), p.evaluate('({d:S.d,k:S.k,f:$("f").value,t:$("msg").textContent,state:journeySaveState()})')
            p.reload()
            assert p.evaluate('S.d[0].com===4000 && S.d[0].ing===80000')
        assert not errors,errors
        p.close()
    browser.close()
print('PASS: budget drafts survive month navigation and another row reset; report layout and both fixed commission save paths.')
