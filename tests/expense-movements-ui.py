"""Exercise the phone and desktop movements table with synthetic local data."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

origin = 'http://expense-table.local'
public = Path(__file__).resolve().parents[1] / 'public'
with sync_playwright() as w:
    browser=w.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':320,'height':840}, is_mobile=True, has_touch=True)
    failures=[]
    page.on('pageerror', lambda err:failures.append(str(err)))
    def route(r):
        u=r.request.url
        if not u.startswith(origin+'/'):return r.abort()
        name=urlparse(u).path[1:] or 'index.html'
        f=public/name
        return r.fulfill(path=f) if f.parent==public and f.is_file() else r.fulfill(status=404,body='')
    page.route('**/*',route);page.goto(origin)
    page.evaluate('''() => {
        const f = iso(new Date());
        S.g = [
          {id:701,f,c:"Gasolina",v:123502764,wallet:"nequi",d:"Tanqueada y revisión <nota guardada>"},
          {id:702,f,c:"Mantenimiento",v:34500,m:1,d:"Filtro de aceite"}
        ];
        S.m = [{id:702,f,v:34500,c:"Filtro"}];
        S.b.e = [{id:703,f,c:"Compras",v:9900,n:"Observación personal visible",budgetMonth:nextExpenseBudgetMonth(f)}];
        S.wallets = [{name:"Nequi",balance:200000}];
        all();
    }''')
    page.locator('nav [data-t=gas]').click()
    page.locator('#t-gas [data-work-switch=history]').click()
    table=page.get_by_role('table',name='Movimientos de gastos')
    expect(table).to_be_visible()
    expect(table.get_by_role('columnheader',name='Fecha')).to_be_visible()
    expect(table.get_by_role('columnheader',name='Categoría')).to_be_visible()
    expect(table.get_by_role('columnheader',name='Valor')).to_be_visible()
    expect(table).to_contain_text('Nequi · Tanqueada y revisión <nota guardada>')
    expect(table).to_contain_text('$123.502.764')
    expect(page.locator('#gsum')).to_contain_text('$123.537.264')
    for width in (320,375,402,1440):
        page.set_viewport_size({'width':width,'height':840})
        assert table.evaluate('(el)=>el.scrollWidth<=el.clientWidth+1'), width
        assert page.locator('#hist').evaluate('(el)=>el.scrollWidth<=el.clientWidth+1'), width
        menu=table.locator('summary').first
        assert menu.bounding_box()['width']==44, width
        offset=menu.evaluate('(el)=>{const a=el.getBoundingClientRect(),b=el.closest("td").getBoundingClientRect();return Math.abs(a.x+a.width/2-b.x-b.width/2)}')
        assert offset<1, (offset,width)
        if width==402 and os.environ.get('MOTO_EXPENSE_SCREENSHOT'):
            page.screenshot(path=os.environ['MOTO_EXPENSE_SCREENSHOT'])
        print(width, 'px: no horizontal overflow; centered 44 px actions')
    page.locator('#gfc').select_option('Gasolina')
    expect(table.locator('tbody tr')).to_have_count(1)
    expect(page.locator('#gsum')).to_contain_text('$123.502.764')
    page.locator('#expense-search').fill('REVISION')
    expect(table.locator('tbody tr')).to_have_count(1)
    page.locator('#expense-search').fill('repuesto que no existe')
    expect(page.locator('#hist')).to_contain_text('No hay observaciones')
    page.locator('#expense-clear-filters').click()
    expect(page.locator('#expense-search')).to_have_value('')
    expect(page.locator('#gfc')).to_have_value('')
    expect(table.locator('tbody tr')).to_have_count(2)
    page.locator('#gft').select_option('personal')
    expect(table).to_contain_text('Observación personal visible')
    expect(table).to_contain_text('Presupuesto:')
    assert table.locator('time').get_attribute('datetime') == page.evaluate('iso(new Date())')
    page.locator('#gfm').fill(page.evaluate('nextExpenseBudgetMonth(iso(new Date()))'))
    expect(page.locator('#hist')).to_contain_text('Sin gastos para este filtro')
    page.locator('#expense-clear-filters').click()
    expect(page.locator('#gft')).to_have_value('personal')
    expect(table).to_contain_text('Presupuesto:')
    page.locator('#gft').select_option('moto')
    page.locator('#gfc').select_option('')
    edit=table.locator('tr').filter(has_text='Tanqueada')
    edit.locator('summary').focus()
    page.keyboard.press('Enter')
    expect(page.locator('#row-action-sheet').get_by_role('button',name='Editar gasto')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('#row-action-sheet').get_by_role('button',name='Editar gasto')).to_be_hidden()
    edit.locator('summary').click()
    page.locator('#row-action-sheet').get_by_role('button',name='Editar gasto').click()
    expect(page.locator('#expense-note')).to_have_value('Tanqueada y revisión <nota guardada>')
    expect(page.locator('#gv')).to_have_value('$123.502.764')
    page.locator('#cancel-expense').click()
    page.locator('#t-gas [data-work-switch=history]').click()
    row=table.get_by_role('row').filter(has_text='Filtro de aceite')
    row.locator('summary').click()
    page.locator('#row-action-sheet').get_by_role('button',name='Borrar gasto').click()
    expect(row).to_be_visible()
    confirmation=page.get_by_role('dialog',name='Gasto vinculado a un mantenimiento')
    expect(confirmation).to_be_visible()
    confirmation.get_by_role('button',name='Borrar gasto y mantenimiento').click()
    expect(row).to_have_count(0)
    assert page.evaluate('() => !S.m.some(x=>x.id===702) && !S.g.some(x=>x.id===702)')
    assert not failures, failures
    browser.close()
