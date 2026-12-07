import os
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]/'public'
url='http://audit-payments.local'
chrome=os.getenv('CHROMIUM')
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=chrome,args=['--no-sandbox'])
 p=b.new_page(viewport={"width":320,"height":874},color_scheme='dark',timezone_id='America/Bogota')
 p.clock.set_fixed_time(datetime(2026,12,26,12,tzinfo=timezone.utc))
 def handle(route):
  u=route.request.url
  if not u.startswith(url+'/'): return route.abort()
  name=u[len(url)+1:].split('?')[0] or 'index.html'
  file=base/name
  return route.fulfill(path=file) if file.parent==base and file.exists() else route.fulfill(status=404,body='')
 p.route('**/*',handle)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url)
 p.set_default_timeout(4500)
 p.evaluate("""()=>{S.b.payDays={};S.b.cycles={};S.b.e=[];S.b.paidOutside=[];S.b.occurrenceMarks=[];S.vehicleObligations=[];showTab('ini');renderNextPayment(new Date(),0);}""")
 head=p.locator('#next-payment .payment-week-panel:not(.payment-more-weeks) > summary')
 assert head.count()==4
 print("Empty four weeks", head.evaluate_all("nodes=>nodes.map(n=>n.innerText || [...n.querySelectorAll('strong')].map(x=>x.textContent).join('\\n').toUpperCase())"))
 assert [t.splitlines()[0] for t in head.evaluate_all("nodes=>nodes.map(n=>n.innerText || [...n.querySelectorAll('strong')].map(x=>x.textContent).join('\\n').toUpperCase())")]==['ESTA SEMANA','SEMANA 53','SEMANA 1','SEMANA 2']
 assert all('SIN PAGOS' in t for t in head.evaluate_all("nodes=>nodes.map(n=>n.innerText || [...n.querySelectorAll('strong')].map(x=>x.textContent).join('\\n').toUpperCase())"))
 more=p.locator('#next-payment > .payment-more-weeks')
 assert more.get_attribute('open') is None
 assert head.first.is_visible() and not head.last.is_visible()
 p.evaluate("""()=>{const cars=[['mora','Pago anterior','2026-12-24',30000],['actual','Actual','2026-12-27',60000],['sig','Siguiente','2026-12-28',40000],['paid','Ya pagado','2027-01-05',100000],['paid-now','Pagado este mes','2026-12-21',25000],['four','Cuarta semana','2027-01-11',80000],['later','Posterior','2027-01-18',125000]]; S.vehicleObligations=cars.map(([id,name,date,amount])=>({id,name,date,amount})); S.b.occurrenceMarks=[{kind:'vehicle',id:'paid',name:'Ya pagado',date:'2027-01-05',plate:S.mo.placa||''},{kind:'vehicle',id:'paid-now',name:'Pagado este mes',date:'2026-12-21',plate:S.mo.placa||''}];renderNextPayment(new Date(),120000);}""")
 panels=p.locator('#next-payment .payment-week-panel:not(.payment-more-weeks)')
 assert panels.count()==5
 lines=head.evaluate_all("nodes=>nodes.map(n=>n.innerText || [...n.querySelectorAll('strong')].map(x=>x.textContent).join('\\n').toUpperCase())")
 print("Mixed weeks",lines)
 assert [t.splitlines()[0] for t in lines]==['VENCIDOS','ESTA SEMANA','SEMANA 53','SEMANA 1','SEMANA 2']
 assert ['SIN PAGOS' in t for t in lines]==[False,False,False,True,False]
 assert panels.nth(1).locator('.payment-week-content .kv').last.inner_text()=='Falta para cubrir\n$0'
 more.locator(':scope > summary').click()
 panels.nth(2).locator(':scope > summary').click()
 assert panels.nth(2).locator('.payment-week-content .kv').last.inner_text()=='Falta para cubrir\n$10.000'
 panels.nth(4).locator(':scope > summary').click()
 assert panels.nth(4).locator('.payment-week-content .kv').last.inner_text()=='Falta para cubrir\n$80.000'
 assert p.get_by_text('Ver próximas semanas con pagos',exact=True).count()==0
 assert p.locator('#next-payment').get_by_text('Posterior',exact=True).count()==0
 paid=p.locator('#next-payment > .paid-payments')
 assert paid.locator(':scope > summary').inner_text().splitlines()==['PAGADOS DEL MES','$25.000']
 paid.locator(':scope > summary').click()
 paid.locator(':scope > .paid-week-group:not(.paid-month-archive) > summary').click()
 assert paid.get_by_text('Pagado este mes',exact=True).is_visible()
 assert not paid.get_by_text('Ya pagado',exact=True).is_visible()
 archive=paid.locator('.paid-month-archive')
 archive.locator(':scope > summary').click()
 month=archive.locator('.paid-month-group')
 month.locator(':scope > summary').click()
 month.locator(':scope > .paid-week-group > summary').click()
 assert paid.get_by_text('Ya pagado',exact=True).is_visible()
 assert p.evaluate("document.documentElement.scrollWidth===innerWidth") 
 paid.get_by_role('button',name='Desmarcar pago de Ya pagado').click()
 assert '$100.000' in head.nth(3).text_content()
 p.evaluate("renderNextPayment(new Date(2027,0,3,12),120000)")
 assert p.locator('#next-payment').get_by_text('Posterior',exact=True).count()==1
 assert not errors, errors
 print('Validated spillover, negative remainder, overdue, paid, toggling paid, future payments appear only when within range, width 320 px, no JS errors')
 b.close()
