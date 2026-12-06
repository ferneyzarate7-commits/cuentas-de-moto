"""Linked register deletion is explicit and atomic, tested without the cloud."""
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
import os
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/'public'
host='moto-linked-deletion.test'
def route(r):
    u=urlsplit(r.request.url)
    f=root/(u.path[1:] or 'index.html')
    return r.fulfill(path=f) if u.netloc==host and f.parent==root and f.is_file() else r.abort()

with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for width,dark in ((320,False),(390,True)):
        p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,timezone_id='America/Bogota',color_scheme='dark' if dark else 'light')
        p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('**/*',route)
        p.goto('http://'+host)
        p.evaluate("""()=>{
          const f='2026-12-05';
          S.g=[{id:801,f,c:'Mantenimiento',v:100000,m:1,wallet:'nequi',d:'Aceite y filtro'},
               {id:802,f,c:'Mantenimiento',v:30000,m:1,wallet:'nequi',d:'Bujía'},
               {id:803,f,c:'Mantenimiento',v:45000,m:1,wallet:'nequi',d:'Filtro de aire'}];
          S.m=[{id:801,f,c:'Aceite y filtro',v:100000,km:35000,int:2000,g:1},
               {id:802,f,c:'Bujía',v:30000,km:35000,int:8000,g:1},
               {id:803,f,c:'Filtro de aire',v:45000,km:35000,int:6000,g:1}];
          setOdometer(36000);
          S.wallets=[{name:'Nequi',balance:230000}]; all();save();resetUndoBaseline();
        }""")
        p.locator('nav [data-t=gas]').click()
        p.locator('#t-gas [data-work-switch=history]').click()
        def request_from_expense(label):
            row=p.locator('#hist tr').filter(has_text=label)
            row.locator('summary').click()
            p.locator('#row-action-sheet').get_by_role('button',name='Borrar gasto').click()
        d=p.get_by_role('dialog',name='Gasto vinculado a un mantenimiento')
        request_from_expense('Aceite y filtro')
        expect(d).to_be_visible()
        expect(d.get_by_role('button',name='Cancelar')).to_be_focused()
        expect(d).to_contain_text('$100.000 vuelven al saldo de Nequi')
        assert d.bounding_box()['width']<=width
        for button in d.get_by_role('button').all():
            assert button.bounding_box()['height']>=44
        p.keyboard.press('Escape')
        expect(d).to_be_hidden()
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance]')==[3,3,230000]
        open_row=p.locator('#hist tr').filter(has_text='Aceite y filtro')
        if open_row.locator('details[open]').count():open_row.locator('summary').click()
        request_from_expense('Aceite y filtro')
        p.evaluate("""()=>{window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};}""")
        d.get_by_role('button',name='Borrar solo el gasto').click()
        expect(d.get_by_role('status')).to_contain_text('Nada se borró')
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance]')==[3,3,230000]
        p.evaluate('()=>{Storage.prototype.setItem=window.realSet}')
        d.get_by_role('button',name='Borrar solo el gasto').click()
        expect(d).to_be_hidden()
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance,S.m.find(x=>x.id===801).g,odometerValue()]')==[2,3,330000,0,36000]
        assert p.evaluate("nextM().some(x=>x.c==='Aceite y filtro' && x.next===37000)")
        request_from_expense('Bujía')
        d.get_by_role('button',name='Borrar gasto y mantenimiento').click()
        expect(d).to_be_hidden()
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance]')==[1,2,360000]
        p.locator('#moto-trigger').click()
        p.locator('[data-moto-route=maintenance]').click()
        p.get_by_text('Historial de mantenimiento',exact=True).click()
        p.locator('#mhist .item').filter(has_text='Filtro de aire').get_by_role('button').click()
        expect(d).to_be_visible()
        d.get_by_role('button',name='Borrar solo el mantenimiento').click()
        expect(d).to_be_hidden()
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance,!!S.g[0].m]')==[1,1,360000,False]
        p.reload()
        assert p.evaluate('[S.g.length,S.m.length,S.wallets[0].balance,odometerValue()]')==[1,1,360000,36000]
        assert not errors,errors
        p.close()
    print('PASS: cancel, preserve maintenance, both, reverse preservation, storage rollback, signed wallet refund once, odometer unchanged')
