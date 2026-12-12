"""All expense-history filters paginate; calculations still see all matched records."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/'public'
host='mi-moto-expense-pages.test'
with sync_playwright() as w:
    b=w.webkit.launch()
    for width in (320,402):
        p=b.new_page(viewport={'width':width,'height':874},color_scheme='dark',timezone_id='America/Bogota',is_mobile=True,has_touch=True)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,9,15,tzinfo=timezone.utc))
        def serve(r):
            u=urlsplit(r.request.url); f=root/(u.path.lstrip('/') or 'index.html')
            if u.hostname!=host or not f.is_file() or f.parent!=root:return r.abort()
            if f.name=='supabase.js':return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
            r.fulfill(path=f)
        p.route('**/*',serve)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto('https://'+host+'/')
        p.evaluate("""()=>{
            S.g=Array.from({length:600},(_,i)=>({id:10000+i,c:'Gasolina',f:'2026-12-09',v:1000,d:i<17?'sintético destacado':'sintético normal',wallet:'nequi'}));
            S.b.e=Array.from({length:31},(_,i)=>({id:20000+i,c:'Comida',f:'2026-12-09',budgetMonth:i<16?'2027-01':'2026-12',v:2000,n:'Nota',wallet:'nequi'}));
            S.wallets=[{name:'Nequi',balance:1000000}];
            $('gft').value='moto';$('gfm').value='2026-12';
            showTab('gas');window.MotoTabs.select('gas','history');renderHist();
            window.historyFixture=JSON.stringify(S);
        }""")
        nxt=p.locator('#expense-budget-page-next');prev=p.locator('#expense-budget-page-prev')
        badge=p.locator('#expense-budget-count'); actions=p.locator('#hist button[data-a=e]')
        expect(actions).to_have_count(15)
        expect(badge).to_have_text('Mostrando 1–15 de 600')
        expect(p.locator('#gsum')).to_contain_text('$600.000')
        assert p.locator('#hist').evaluate("e=>e.querySelectorAll('*').length<400")
        seen=lambda:actions.evaluate_all('els=>els.map(e=>e.dataset.id)')
        first=seen();nxt.tap();second=seen()
        assert len(set(first+second))==30
        expect(badge).to_have_text('Mostrando 16–30 de 600')
        expect(p.locator('#gsum')).to_contain_text('$600.000')
        expect(p.locator('#expense-search')).to_be_hidden()
        expect(p.locator('#expense-filters-caption')).to_contain_text('Moto')
        p.locator('#expense-filters > summary').tap()
        p.locator('#expense-search').fill('destacado')
        expect(p.locator('#expense-filters-caption')).to_contain_text('Búsqueda activa')
        expect(badge).to_have_text('Mostrando 1–15 de 17')
        expect(p.locator('#gsum')).to_contain_text('$17.000')
        nxt.tap()
        expect(actions).to_have_count(2)
        expect(nxt).to_be_disabled()
        expect(badge).to_be_focused()
        prev.tap();expect(actions).to_have_count(15)
        p.locator('#expense-clear-filters').tap()
        expect(badge).to_have_text('Mostrando 1–15 de 600')
        p.locator('#gft').select_option('personal')
        expect(badge).to_have_text('Mostrando 1–15 de 31')
        expect(p.locator('#gsum')).to_contain_text('$62.000')
        nxt.tap();nxt.tap()
        expect(actions).to_have_count(1)
        p.locator('#expense-month-basis').select_option('budget')
        expect(p.locator('#expense-budget-pager')).to_be_hidden()
        expect(p.locator('#gsum')).to_contain_text('$30.000')
        p.locator('#gfm').fill('2027-01')
        expect(badge).to_have_text('Mostrando 1–15 de 16')
        expect(p.locator('#gsum')).to_contain_text('$32.000')
        nxt.tap();expect(actions).to_have_count(1)
        assert p.evaluate('JSON.stringify(S)===window.historyFixture')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert not errors,errors
        print(f'PASS {width}: 600 gastos, 15 por página, filtros independientes y totales completos.')
        p.close()
