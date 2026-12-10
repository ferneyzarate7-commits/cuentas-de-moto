"""Check uninterrupted dates and the journey income form with synthetic amounts."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os
from playwright.sync_api import sync_playwright, expect

public = Path(__file__).resolve().parents[1] / 'public'
host = 'moto-layout.test'
def route(request):
    url = urlsplit(request.request.url)
    if url.netloc != host:
        return request.abort()
    file = public / (url.path[1:] or 'index.html')
    if file.parent == public and file.is_file():
        return request.fulfill(path=file)
    return request.fulfill(status=404)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    page = browser.new_page(viewport={'width':320,'height':840}, is_mobile=True, has_touch=True, timezone_id='America/Bogota')
    page.clock.set_fixed_time(datetime(2026,12,5,17,tzinfo=timezone.utc))
    page.route('**/*', route)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(f'http://{host}')
    page.evaluate("""() => {
      const f='2026-12-05';
      S.ax=['Aplicación de transporte con nombre muy largo'];
      syncApps();
      S.d=[{id:21,f,app:'Didi',ing:123502764,com:12000000,day:1},{id:22,f,app:S.ax[0],ing:400000,com:30000,day:1}];
      S.k={[f]:{km:194.3,h:4.5}};
      S.g=[{id:23,f,c:'Gasolina',v:123502764,d:'Nota del movimiento'}];
      buildDay();loadDay();all();
    }""")
    date_fits = """e => {
        const range = document.createRange();
        range.selectNodeContents(e);
        const fragments = [...range.getClientRects()];
        const cell = e.closest('td').getBoundingClientRect();
        return fragments.length === 1 && fragments[0].left >= cell.left-.5 &&
            fragments[0].right <= cell.right+.5 && getComputedStyle(e).whiteSpace === 'nowrap';
    }"""
    for width in (320,375,402,430,1440):
        page.set_viewport_size({'width':width,'height':840})
        for tab, root in [('reg','#histI'),('gas','#hist')]:
            page.locator(f'nav [data-t={tab}]').click()
            page.locator(f'#t-{tab} [data-work-switch=history]').click()
            time = page.locator(f'{root} tbody time').first
            expect(time).to_have_text('SÁB | 05-12-26')
            expect(time).to_have_attribute('datetime','2026-12-05')
            assert time.evaluate(date_fits), (width,tab)
            assert page.locator(f'{root} table').evaluate('e => e.scrollWidth <= e.clientWidth+1')
        page.locator('nav [data-t=reg]').click()
        page.locator('#t-reg [data-work-switch=register]').click()
        more=page.locator('#toggle-journey-apps')
        if more.get_attribute('aria-expanded')=='false':
            more.click()
        expect(page.locator('#i_Didi')).to_have_value('$123.502.764')
        expect(page.locator('#i_Uber')).to_be_visible()
        page.locator('#i_Didi').focus()
        page.locator('[data-bonus-kind="daily"]').click()
        page.locator('#bonus-amount').fill('50000')
        page.locator('#bonus-done').click()
        expect(page.locator('#day-value')).to_have_text('$123.952.764')
        page.locator('[data-bonus-app="Didi"]').click()
        page.locator('[data-bonus-kind="daily"]').click()
        page.locator('#bonus-amount').fill('')
        page.locator('#bonus-done').click()
        expect(page.locator('#xb')).to_have_count(0)
        expect(page.locator('#f-weekday')).to_have_text('SÁB | 05-12-26')
        for group in page.locator('#t-reg :is(.journey-pair,.journey-app-fields):visible').all():
            assert group.evaluate("""e => {
              const boxes = [...e.querySelectorAll(':scope > label, :scope > .journey-app-slot > label')].map(label => ({
                label:label.getBoundingClientRect(),
                text:label.firstElementChild.getBoundingClientRect(),
                input:label.querySelector('input').getBoundingClientRect()
              }));
              return boxes.every(({label,text,input},i) =>
                text.bottom+1.9<=input.top && input.height>=43.9 && Math.abs(label.width-boxes[0].label.width)<.75 &&
                boxes.slice(i+1).every(other => label.right<=other.label.left+.1 || label.bottom<=other.label.top+.1));
            }"""), width
        assert page.locator('#approws .income-field span').first.evaluate(
          "e => getComputedStyle(e).fontSize===getComputedStyle(document.querySelector('.journey-pair label span')).fontSize")
        assert page.evaluate("""() => {
          const e=id=>document.getElementById(id).getBoundingClientRect();
          return e('journey-meta-title').top<e('journey-app-title').top && e('journey-app-title').top<e('day-value').top
            && e('day-value').right<=e('addD').left+0.5 && e('addD').height>=43.9;
        }"""), width
        for group in page.locator('#t-reg :is(.journey-pair,.journey-app-fields,.journey-meta-top,.journey-live-total)').all():
            assert group.evaluate('e => e.scrollWidth<=e.clientWidth+1'), (width,group)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        print(width,'px: complete dates, no overflow, aligned app fields and Bono')
    page.locator('#f').fill('2026-12-04')
    expect(page.locator('#f-weekday')).to_have_text('VIE | 04-12-26')
    expect(page.locator('#day-value')).to_have_text('$0')
    page.locator('#f').fill('2026-12-05')
    expect(page.locator('#i_Didi')).to_have_value('$123.502.764')
    assert not errors, errors
    browser.close()
