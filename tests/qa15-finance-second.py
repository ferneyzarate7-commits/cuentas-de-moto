"""Mi Moto: robust budget alert; exact cash; stable and symmetric custom date range and goal."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/'public'
host='finance-second.test'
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
    for width, color in [(320,'dark'),(402,'dark'),(430,'light')]:
        p=browser.new_page(viewport={'width':width,'height':844},has_touch=True,is_mobile=True,
                           color_scheme=color,timezone_id='America/Bogota')
        p.clock.set_fixed_time(datetime(2027,1,11,16,tzinfo=timezone.utc))
        p.route('**/*',route)
        errors=[]
        p.on('pageerror', lambda err: errors.append(str(err)))
        p.goto('https://'+host)
        p.evaluate("""()=>{
          S.b={cat:{Arriendo:250000},e:[],payDays:{Arriendo:15},cycles:{},monthlyDueFrom:'2026-12',
            paidOutside:[],occurrenceMarks:[],alertThreshold:80};
          S.openingBalances={'2027-01':10050};
          S.d=[{id:33,f:'2027-01-11',app:'Didi',ing:1400,com:0,day:1}];
          save({requireLocal:true});all();buildBud();
        }""")
        expect(p.locator('#in')).to_have_text('$11.000')
        p.locator('#balance-exact-open').tap()
        expect(p.locator('#balance-exact')).to_be_visible()
        expect(p.locator('#balance-exact-lines dd')).to_have_text(['$10.050','+$1.400','$11.450'])
        p.get_by_role('button',name='Cerrar desglose').tap()
        expect(p.locator('#balance-exact')).to_be_hidden()
        expect(p.locator('#balance-exact-open')).to_be_focused()
        p.evaluate("""()=>{S.d[0].com=0.51;renderIni()}""")
        p.locator('#balance-exact-open').tap()
        expect(p.locator('#balance-exact-lines dd')).to_have_text(['$10.050','+$1.399,49','$11.449,49'])
        p.get_by_role('button',name='Cerrar desglose').tap()

        a,b=[p.locator('#fixed-metrics .fixed-metric').nth(i) for i in (0,1)]
        ab,bb=a.bounding_box(),b.bounding_box()
        assert ab and bb and abs(ab['width']-bb['width'])<1 and abs(ab['height']-bb['height'])<1
        av,bv=a.locator('strong').bounding_box(),b.locator('strong').bounding_box()
        assert av['y']<bv['y'] and abs((av['x']+av['width'])-(bv['x']+bv['width']))<1
        assert abs(p.locator("#home-fixed-progress").bounding_box()["height"]-p.locator("#t-ini .hero").bounding_box()["height"]) < 1

        p.locator('nav [data-t=res]').tap()
        p.locator('#chips [data-p=cus]').tap()
        start,end=p.locator('#fc1'),p.locator('#fc2')
        expect(start).to_have_value('2027-01-11')
        expect(end).to_have_value('2027-01-11')
        prior=p.locator('#finance-selected-period').inner_text()
        end.fill('2027-01-09')
        expect(start).to_have_value('2027-01-11')
        expect(end).to_have_value('2027-01-09')
        expect(end).to_have_attribute('aria-invalid','true')
        expect(p.locator('#frange-status')).to_contain_text('Se mantiene: 11/01/2027.')
        assert p.locator('#finance-selected-period').inner_text()==prior
        p.evaluate('renderRes()')
        assert p.locator('#finance-selected-period').inner_text()==prior
        ab=start.locator('..').bounding_box();bb=end.locator('..').bounding_box()
        assert abs(ab['width']-bb['width'])<1 and abs(ab['y']-bb['y'])<1 and ab['height']>=44
        p.locator('#frange-swap').tap()
        expect(start).to_have_value('2027-01-09')
        expect(end).to_have_value('2027-01-11')
        expect(start).to_have_attribute('aria-invalid','false')
        expect(p.locator('#frange-swap')).to_be_hidden()
        expect(p.locator('#finance-selected-period')).to_contain_text('09/01/2027 a 11/01/2027')
        expect(p.locator('#fc1-weekday')).to_have_text('09/01/2027')

        p.locator('nav [data-t=bud]').tap()
        p.evaluate("""()=>{
          window.putOrig=Storage.prototype.setItem;
          Storage.prototype.setItem=function(k,v){if(k===cacheKey)throw new DOMException('Synthetic','QuotaExceededError');return putOrig.call(this,k,v)};
        }""")
        alert=p.locator('#budget-alert-threshold')
        expect(alert).to_have_value('80')
        alert.select_option('90')
        expect(alert).to_have_value('80')
        expect(p.locator('#budget-alert-feedback')).to_have_text('No se guardó 90 %. Sigue activo 80 %.')
        expect(p.locator('#budget-alert-retry')).to_be_visible()
        assert p.evaluate('S.b.alertThreshold')==80
        p.evaluate('()=>{Storage.prototype.setItem=window.putOrig}')
        p.locator('#budget-alert-retry').tap()
        expect(alert).to_have_value('90')
        expect(alert).to_be_focused()
        expect(p.locator('#budget-alert-feedback')).to_have_text('Alerta activa en 90 %.')
        p.reload()
        assert p.evaluate('S.b.alertThreshold')==90
        assert not errors,errors
        p.close()
    browser.close()
print('PASS: alert storage rollback and retry, exact available balance, valid date ranges and compact goal (320/402/430).')
