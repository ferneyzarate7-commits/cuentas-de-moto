from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
import sys
base=Path(__file__).resolve().parents[1]
assets=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'public'
host='moto-quotes-qa.test'
def serve(q):
 u=urlsplit(q.request.url);f=(assets/(u.path.lstrip('/') or 'index.html')).resolve()
 if u.hostname!=host or not f.is_file() or not f.is_relative_to(assets):return q.abort()
 if f.name=='supabase.js':return q.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type='application/javascript')
 q.fulfill(path=f)
with sync_playwright() as w:
 b=w.webkit.launch()
 p=b.new_page(viewport={'width':402,'height':874},has_touch=True,is_mobile=True,color_scheme='dark',timezone_id='America/Bogota')
 p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
 p.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc));p.route('**/*',serve)
 errs=[];p.on('pageerror',lambda error:errs.append(str(error)))
 p.goto('https://'+host)
 p.evaluate("""()=>{
 const f='2026-12-05';
 S.cx=['Filtro de prueba','Accesorio único','Accesorio ÚNICO','Café'];
 S.pc={'Filtro de prueba':{desc:'Cotización original',rmin:0,rmax:125000,lmin:0,lmax:25000},
 'Accesorio único':{desc:'Otra cotización',rmin:50000,rmax:100000,lmin:0,lmax:0}};
 S.m=[{id:10,c:'Filtro de prueba',f,km:10000,int:1000,mes:0,v:0},{id:11,c:'Accesorio único',f,km:10000,int:1000,mes:0,v:0}];
 save({requireLocal:true});all()
 }""")
 def open_parts():
  p.locator('#moto-trigger').tap()
  p.locator('[data-moto-route=maintenance]').tap()
  p.locator('#parts-list').evaluate("e=>e.closest('details').open=true")
  p.locator('.part-editor').evaluate('e=>e.open=true')
 open_parts();assert not errs,errs
 initial=p.evaluate('JSON.stringify(S.cx)')
 for name in ('    fILTrO de PrUeBA   ','Cafe\u0301','accesorio único','aCEITE DE MOTOR'):
  p.locator('#mcn').fill(name)
  p.locator('#mca').tap()
  assert p.evaluate('JSON.stringify(S.cx)')==initial,name
 p.locator('#mcn').fill('Perno de ejemplo')
 p.locator('#mca').tap()
 expect(p.locator('#pcc')).to_have_value('Perno de ejemplo')
 assert p.evaluate("S.cx.includes('Accesorio único') && S.cx.includes('Accesorio ÚNICO')")
 print('F07: duplicados por caja, espacios exteriores y NFC; existentes conservados; altas nuevas')
 # Drafts must not affect the other component nor mutate storage before Save.
 previous=p.evaluate('JSON.stringify(S.pc)')
 p.locator('#pcc').select_option('Filtro de prueba')
 p.locator('#pdesc').fill('Borrador uno')
 p.locator('#pr1').fill('74.000')
 p.locator('#pcc').select_option('Accesorio único')
 expect(p.locator('#pdesc')).to_have_value('Otra cotización')
 p.locator('#pdesc').fill('Borrador dos')
 p.locator('#parts-list [data-part="Filtro de prueba"]').tap()
 expect(p.locator('#pdesc')).to_have_value('Borrador uno')
 expect(p.locator('#pr1')).to_have_value('74.000')
 p.keyboard.press('Escape')
 open_parts()
 expect(p.locator('#pdesc')).to_have_value('Borrador uno')
 assert p.evaluate('JSON.stringify(S.pc)')==previous
 p.locator('#pcc').select_option('Accesorio único')
 expect(p.locator('#pdesc')).to_have_value('Borrador dos')
 p.locator('#addP').tap()
 assert p.evaluate("S.pc['Accesorio único'].desc==='Borrador dos' && S.pc['Filtro de prueba'].desc==='Cotización original'")
 # Max-only quotes show ceilings for individual estimate and the combined total.
 text=p.locator('#mnext').text_content()
 assert 'Estimado: Hasta $150.000' in text,text
 assert 'Estimado de los listados con cotización: Hasta $250.000' in text,text
 assert '$0 –' not in text,text
 p.evaluate("""()=>{S.pc['Accesorio único']={rmin:50000,rmax:0,lmin:0,lmax:0};renderMoto2()}""")
 text=p.locator('#mnext').text_content()
 assert 'Estimado: Desde $50.000' in text and 'Sin rango total confirmado' in text,text
 assert not errs,errs
 print('F08: borradores separados por selector, Editar y reabrir; sin autoguardado')
 print('F09: tope individual y combinado; mínimo solo y extremos no combinables')
