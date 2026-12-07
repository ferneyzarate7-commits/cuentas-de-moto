"""Mobile and desktop sanity checks for Inicio and Cuadre, using synthetic balances."""
from datetime import datetime, timezone
from pathlib import Path
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]/'public'
ORIGIN='http://wallet-layout.test'

def route(r):
    url=urlsplit(r.request.url)
    if url.netloc != 'wallet-layout.test':
        return r.abort()
    file=ROOT/(url.path[1:] or 'index.html')
    return r.fulfill(path=file) if file.parent == ROOT and file.is_file() else r.fulfill(status=404)

with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    p=b.new_page(viewport={'width':320,'height':840},is_mobile=True,has_touch=True,timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2026,12,5,19,tzinfo=timezone.utc))
    p.route('**/*',route)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(ORIGIN)
    p.evaluate("""() => {
      const f=iso(new Date());
      S.k={[f]:{km:50,h:4.5}};
      S.openingBalances={'2026-12':123456789};
      all();
    }""")
    btn=p.locator('#wallet-toggle')
    btn.click()
    expect(btn).to_have_attribute('aria-expanded','true')
    expect(p.locator('#wallet-list')).to_contain_text('Aún no hay cuentas')
    expect(p.locator('#wallet-summary b')).to_have_text(['$123.456.789','—','—'])
    p.evaluate("""() => {
      S.wallets=[{name:'BBVA',balance:120000000},{name:'Nombre de una billetera muy larga',balance:3000000},{name:'Efectivo',balance:0},{name:'Nequi',balance:0}];
      all();
    }""")
    expect(p.locator('#wallet-summary b')).to_have_text(['$123.456.789','$123.000.000','$456.789'])
    expect(p.locator('#wallet-summary .wallet-short')).to_contain_text('Falta dinero')
    for width in [320,375,402,430,1440]:
        p.set_viewport_size({'width':width,'height':840})
        for scheme in ['light','dark']:
            p.emulate_media(color_scheme=scheme)
            metric=p.locator('#home-journey-metrics')
            expect(metric).to_have_text('50 Km | 4.5 Hr')
            result=p.evaluate("""() => {
              const bg=x=>getComputedStyle(x).backgroundColor;
              const cards=[...document.querySelectorAll('#imini > .tile,.home-operations > .home-operation')].map(bg);
              const buttons=[...document.querySelectorAll('.home-actions > button')].slice(0,2).map(bg);
              const metrics=document.querySelector('#home-journey-metrics');
              const ranges=[...metrics.children].map(el=>{const r=document.createRange(); r.selectNodeContents(el);return r.getBoundingClientRect()});
              const box=metrics.getBoundingClientRect();
              const headings=[...document.querySelectorAll('#t-ini .home-card-grid :is(.tile-title,.home-operation > h2)')];
              const offsets=headings.map(e=>e.getBoundingClientRect().top-e.closest('.card').getBoundingClientRect().top);
              const icon=document.querySelector('.wallet-remove svg').getBoundingClientRect();
              const menu=document.querySelector('.wallet-remove').getBoundingClientRect();
              const balances=[...document.querySelectorAll('.wallet-account')].map(x=>x.getBoundingClientRect());
              const wallet=document.querySelector('#wallet-card');
              return [cards.length===6 && new Set(cards).size===1 && cards[0]!==buttons[0] && buttons[0]===buttons[1],
                ranges.every(rr=>rr.left>=box.left-.6 && rr.right<=box.right+.6) && Math.abs(ranges[0].top-ranges[1].top)<1,
                Math.max(...offsets)-Math.min(...offsets)<1,
                Math.abs(icon.x+icon.width/2-menu.x-menu.width/2)<.5 &&
                Math.abs(icon.y+icon.height/2-menu.y-menu.height/2)<.5,
                balances[0].top===balances[1].top && balances[1].top===balances[2].top &&
                balances[3].top>balances[2].top && Math.abs(balances[0].width-balances[2].width)<.1,
                wallet.scrollWidth<=wallet.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth+1];
            }""")
            assert all(result),(width,scheme,result)
        print(width,'px: jornada intacta, superficies uniformes y cuadre sin desbordes en claro/oscuro')
    p.evaluate("""() => {S.k[iso(new Date())]={km:9876543210,h:123456789.5};renderIni()}""")
    for width in [320,375,402,430]:
        p.set_viewport_size({'width':width,'height':840})
        assert p.locator('#home-journey-metrics').evaluate("""e=>{
          const b=e.getBoundingClientRect();
          return [...e.children].flatMap(el=>{const r=document.createRange();r.selectNodeContents(el);return [...r.getClientRects()];})
            .every(r=>r.left>=b.left-.5 && r.right<=b.right+.5);
        }"""),width
    field=p.get_by_role('textbox',name='BBVA',exact=True)
    field.fill('120000100')
    field.press('Enter')
    expect(field).to_have_value('$120.000.100')
    field.fill('')
    field.press('Tab')
    expect(field).to_have_value('$120.000.100')
    field.fill('140000000')
    field.press('Escape')
    expect(field).to_have_value('$120.000.100')
    field.fill('123456789')
    p.locator('#ruta-wallet-sheet-title').click()
    expect(field).to_have_value('$123.456.789')
    expect(p.locator('#wallet-summary .wallet-over')).to_contain_text('$3.000.000')
    p.locator('#opening-editor summary').click()
    p.locator('#opening-amount').fill('126456789')
    p.get_by_role('button',name='Confirmar saldo inicial').click()
    expect(p.locator('#wallet-summary b')).to_have_text(['$126.456.789','$126.456.789','$0'])
    p.evaluate("""() => { const f=iso(new Date()); S.g.push({id:444,f,c:'Gasolina',v:10,wallet:'bbva'}); }""")
    p.get_by_role('button',name='Eliminar saldo de BBVA',exact=True).click()
    expect(p.locator('#msg')).to_contain_text('vinculada a gastos')
    p.evaluate("() => { S.g=S.g.filter(x=>x.id!==444); }")
    p.once('dialog',lambda d:d.dismiss())
    p.get_by_role('button',name='Eliminar saldo de BBVA',exact=True).click()
    expect(p.locator('#wallet-list')).to_contain_text('BBVA')
    p.once('dialog',lambda d:d.accept())
    p.get_by_role('button',name='Eliminar saldo de BBVA',exact=True).click()
    expect(p.locator('#wallet-list')).not_to_contain_text('BBVA')
    p.locator('#ruta-wallet-sheet .ruta-sheet-close').click()
    expect(btn).to_have_attribute('aria-expanded','false')
    expect(p.locator('#wallet-card')).to_be_hidden()
    assert not errors,errors
    b.close()
