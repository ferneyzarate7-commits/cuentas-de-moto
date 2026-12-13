"""Mobile synthetic visual acceptance: same records, larger controls, no duplicate lists."""
import re
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]/'public'
host='mi-moto-auditoria-visual.test'
with sync_playwright() as w:
    b=w.webkit.launch()
    for width,theme in ((320,'dark'),(402,'dark'),(402,'light')):
        p=b.new_page(viewport={'width':width,'height':874},is_mobile=True,has_touch=True,color_scheme=theme,
                     timezone_id='America/Bogota')
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.clock.set_fixed_time(datetime(2026,12,9,19,tzinfo=timezone.utc))
        def serve(r):
            u=urlsplit(r.request.url)
            f=root/(u.path.lstrip('/') or 'index.html')
            if u.hostname!=host or not f.is_file() or f.parent!=root:return r.abort()
            if f.name=='supabase.js':return r.fulfill(body='window.MotoCloud={currentUser:async()=>null};',content_type='application/javascript')
            return r.fulfill(path=f)
        p.route('**/*',serve)
        errs=[]
        p.on('pageerror',lambda e:errs.append(str(e)))
        p.goto('https://'+host)
        p.evaluate("""()=>{
          const f='2026-12-09';
          S.b.cat={Agua:20000,Internet:45000};S.b.payDays={Agua:3,Internet:10};S.b.cycles={};S.b.e=[];
          S.g=[{id:501,f,c:'Gasolina',v:12000,wallet:'nequi',d:'Tanqueada y revisión del nivel de aceite'}];
          S.d=[{id:502,f,app:'Didi',ing:100000,com:5000,day:1}];S.k={[f]:{km:65,h:4.5}};
          S.s.gmode='real';S.s.mmode='real';S.odo={value:37000,date:f,km:65};S.mo.km=37000;
          S.vehicleObligations=[];S.wallets=[{name:'Nequi',balance:200000}];buildBud();all();loadDay();
          window.visualInitial=JSON.stringify(S);
        }""")
        # Actual tap near the title, outside the old button's box.
        target=p.locator('.net-tile')
        assert target.evaluate("""r=>{const a=r.getBoundingClientRect(),x=a.left+a.width/2,y=a.top+8;
              return !!document.elementFromPoint(x,y)?.closest('.net-basis-link');}""")
        q=target.bounding_box()
        p.touchscreen.tap(q['x']+q['width']/2,q['y']+8)
        expect(p.locator('#home-detail')).to_be_visible()
        p.keyboard.press('Escape')
        expect(p.locator('#home-detail')).to_be_hidden()
        expect(p.locator('#home-payment-summary .home-due-late')).to_contain_text('Agua')
        expect(p.locator('#home-payment-summary th[aria-label="Semana 50"]')).to_have_text('50')
        expect(p.locator('#ruta-payments input[data-payment-check]')).to_have_count(0)
        p.locator('#ruta-open-agenda').tap()
        expect(p.locator('#agenda-selected-month .agenda-month-table')).to_have_count(1)
        expect(p.locator('#agenda-selected-month .agenda-late-row')).to_contain_text('Agua')
        expect(p.locator('#agenda-selected-month input[data-payment-check]').first).to_have_attribute('aria-label',re.compile('^Marcar como pagado: '))
        p.locator('[data-agenda-month="2027-01"]').tap()
        p.evaluate('renderIni()')
        expect(p.locator('#agenda-selected-month')).to_have_attribute('data-due-month','2027-01')
        p.keyboard.press('Escape')
        expect(p.locator('#ruta-open-agenda')).to_be_focused()
        p.locator('nav [data-t=reg]').tap()
        p.locator('#t-reg [data-work-switch=history]').tap()
        expect(p.locator('#histI .ruta-history-hero strong')).to_have_text('$95.000')
        expect(p.locator('#histI tfoot')).to_have_count(0)
        expect(p.locator('#histI tbody td.journey-income')).to_have_text('$95.000')
        p.locator('nav [data-t=gas]').tap()
        p.locator('#t-gas [data-work-switch=history]').tap()
        expect(p.locator('#hist .expense-has-detail td').nth(1)).to_have_text('Gasolina')
        expect(p.locator('#hist .expense-detail-row td')).to_have_text('Nequi · Tanqueada y revisión del nivel de aceite')
        assert p.locator('#hist .expense-detail-row td').evaluate('x=>x.colSpan===4')
        expect(p.locator('#hist .expense-row-menu summary')).to_be_visible()
        p.locator('nav [data-t=res]').tap()
        expect(p.locator('.ruta-day-number time')).to_have_attribute('datetime','2026-12-09')
        assert p.locator('.ruta-day-number .daily-value').text_content()==p.locator('#ievo .daily-value').text_content()
        p.locator('#chips [data-p=semana]').tap()
        expect(p.locator('#ruta-trend-graphic .ruta-column-chart')).to_be_visible()
        expect(p.locator('.ruta-day-number')).to_have_count(0)
        assert p.evaluate('JSON.stringify(S)===window.visualInitial')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert not errs,errs
        print(f'PASS {width} {theme}: tarjetas, agenda, tabla, historial, finanzas y registros intactos')
        p.close()
