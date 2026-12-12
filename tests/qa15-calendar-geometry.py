"""Dark mobile toolbar, Bogotá midnight, retry with fake cloud; no live records."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/'public'
host='moto-calendar107.test'
def router(r):
    u=urlsplit(r.request.url);f=root/(u.path.lstrip('/') or 'index.html')
    if u.hostname!=host or not f.is_relative_to(root) or not f.is_file():return r.abort()
    if f.name=='supabase.js':
        return r.fulfill(content_type='application/javascript',body="""window.calls=0;window.nextCloud='error';window.MotoCloud={
            currentUser:async()=>null,readAccount:async()=>({version:1}),writeAccount:async()=>{window.calls++;
            if(nextCloud==='error')throw Error('simulado');if(nextCloud==='conflict')return null;return {version:2};}};""")
    return r.fulfill(path=f)
with sync_playwright() as w:
 b=w.webkit.launch()
 for width,theme,tz in [(320,'dark','Asia/Tokyo'),(390,'dark','UTC'),(402,'dark','UTC'),(430,'light','America/Bogota')]:
    p=b.new_page(viewport={'width':width,'height':874},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id=tz)
    p.route('**/*',router)
    p.clock.set_fixed_time(datetime(2026,12,12,3,tzinfo=timezone.utc))
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('https://'+host+'/')
    assert p.evaluate('[motoDay(),motoClock(),iso(motoCivilDate())]')==['2026-12-11','22:00','2026-12-11']
    expect(p.locator('#f')).to_have_value('2026-12-11')
    p.locator('#home-fixed-progress > summary').tap()
    p.locator('#fixed-calendar > summary').tap()
    p.locator('#fixed-calendar-year').select_option('2027')
    p.locator('#fixed-calendar-month').select_option('2')
    expect(p.locator('#fixed-calendar-count')).to_have_text('20 días hábiles')
    math=p.evaluate("""()=>{
      const measure=id=>document.getElementById(id).getBoundingClientRect();
      const row=measure('fixed-calendar-controls'), count=measure('fixed-calendar-count'), today=measure('fixed-calendar-today');
      const a=measure('fixed-prev-month'),c=measure('fixed-next-month');
      return [today.top-row.bottom,today.left-count.right,today.width,count.height,a.height,c.height,document.documentElement.scrollWidth-innerWidth];
    }""")
    assert math[0]>=7 and math[1]>=7 and 54<=math[2]<=100 and math[3]<=21 and math[4:6]==[44,44] and math[6]<=1,math
    p.locator('#fixed-calendar-today').tap()
    expect(p.locator('#fixed-calendar-year')).to_have_value('2026')
    expect(p.locator('#fixed-calendar-month')).to_have_value('11')
    expect(p.locator('#fixed-calendar-today')).to_be_hidden()
    p.locator('#fixed-calendar-month').select_option('0')
    p.locator('#fixed-prev-month').tap()
    expect(p.locator('#fixed-calendar-year')).to_have_value('2025')
    expect(p.locator('#fixed-calendar-month')).to_have_value('11')
    p.locator('#fixed-calendar-today').tap()
    festive=p.locator('#fixed-calendar [data-day="2026-12-25"] button')
    # Bring the holiday into view before measuring whether selection shifts the calendar.
    festive.scroll_into_view_if_needed()
    y=festive.bounding_box()['y']+p.evaluate('window.scrollY')
    festive.tap()
    expect(p.locator('#fixed-calendar-detail')).to_contain_text('Navidad')
    expect(p.locator('#fixed-calendar-today')).to_be_visible()
    assert abs(festive.bounding_box()['y']+p.evaluate('window.scrollY')-y)<1
    festive.tap()
    expect(festive).to_have_attribute('aria-pressed','false')
    expect(p.locator('#fixed-calendar-today')).to_be_hidden()
    festive.tap()
    p.locator('#fixed-calendar-today').tap()
    expect(festive).to_have_attribute('aria-pressed','false')
    assert p.locator("nav").evaluate("""e=>{let s=getComputedStyle(e),items=[...e.children].map(x=>x.getBoundingClientRect().width);
       return s.opacity==='1' && s.backdropFilter==='none' && items.length===5 && Math.max(...items)-Math.min(...items)<1}""")
    if width==402:
        p.evaluate("""async()=>{cloudUser={id:'test-sintetico'};revision=1;dirty=true;await synchronize();}""")
        retry=p.locator('#retry-cloud-save')
        expect(retry).to_be_visible()
        p.evaluate("window.nextCloud='ok'")
        retry.tap()
        expect(retry).to_be_hidden()
        expect(p.locator('#cst')).to_contain_text("Sincronizado")
        assert p.evaluate('calls===2 && !dirty')
    assert not errors,errors
    p.close()
    print(f'PASS {width}px {theme}, {tz}: calendario sin choque e inicio del día Bogotá')
 b.close()
