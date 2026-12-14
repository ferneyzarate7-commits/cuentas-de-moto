from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/"public"
def route(r):
 u=urlsplit(r.request.url)
 f=root/(u.path.lstrip("/") or "index.html")
 if u.hostname!="audit121-odo.test" or f.parent!=root or not f.is_file():return r.abort()
 if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
 return r.fulfill(path=f)
with sync_playwright() as p:
 b=p.webkit.launch()
 page=b.new_page(viewport={"width":402,"height":844},color_scheme="dark",timezone_id="America/Bogota",is_mobile=True,has_touch=True)
 page.set_default_timeout(15000)
 page.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc))
 page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
 page.route("**/*",route)
 page.goto("https://audit121-odo.test/")
 page.evaluate("""()=>{const item={id:'vehicle-1',name:'Seguro moto',date:'2026-12-20',amount:180000};S.mo={marca:'Demo',placa:'ABC12D'};S.vehicleObligations=[item];S.b.occurrenceMarks=[{...vehiclePaymentOccurrence(item),paidAt:'2026-12-13'}];all();save({requireLocal:true});}""")
 assert page.evaluate("isMarked(vehiclePaymentOccurrence(S.vehicleObligations[0]))")
 page.locator("#moto-trigger").tap()
 page.get_by_role("button",name="Ver obligaciones",exact=True).tap()
 page.locator("#edit-ob").tap()
 page.locator("#ob-name").fill("Seguro de la moto")
 page.locator("#obs").tap()
 assert page.evaluate("S.vehicleObligations[0].id")=="vehicle-1"
 assert page.evaluate("S.vehicleObligations[0].date")=="2026-12-20"
 assert page.evaluate("S.b.occurrenceMarks.length")==1
 assert page.evaluate("isMarked(vehiclePaymentOccurrence(S.vehicleObligations[0]))")
 expect(page.locator("#obl")).to_contain_text("Pagado")
 assert not page.evaluate("isMarked({...vehiclePaymentOccurrence(S.vehicleObligations[0]),date:'2027-12-20'})")
 assert not page.evaluate("isMarked({...vehiclePaymentOccurrence(S.vehicleObligations[0]),plate:'OTRA'})")
 page.evaluate("$('moto-panel').close()")
 page.evaluate("""()=>{S.m=[{id:301,c:'Aceite de motor',f:'2026-12-01',km:38000,v:5000,mes:6,g:1}]; S.g=[{id:301,c:'Mantenimiento',f:'2026-12-01',v:5000,m:1,wallet:'efectivo',paymentState:'paid'}];S.wallets=[{name:'Efectivo',balance:5000}];all();}""")
 page.evaluate("""()=>{showTab('gas');openExpense('moto',S.g[0]);}""")
 page.locator('#gf').fill('2026-12-05')
 page.locator('#gv').fill('11000')
 page.locator('#addG').tap()
 expect(page.locator('#expense-amount-error')).to_contain_text('Saldo insuficiente')
 assert page.evaluate('[S.g[0].f,S.g[0].v,S.m[0].f,S.wallets[0].balance]')==['2026-12-01',5000,'2026-12-01',5000]
 page.locator('#gv').fill('10000')
 page.locator('#addG').tap()
 assert page.evaluate('[S.g[0].f,S.g[0].v,S.m[0].f,S.wallets[0].balance,nextM()[0].nd]')==['2026-12-05',10000,'2026-12-01',0,'2027-06-01']
 page.evaluate("""()=>{S.m.push({id:302,c:'Filtro de aceite',f:'2026-12-13',km:38000,v:9000,mes:6,g:1});S.g.push({id:302,c:'Mantenimiento',f:'2026-12-15',v:9000,m:1,wallet:'efectivo',paymentState:'scheduled'});all();openExpensePayment('moto',S.g[1]);}""")
 page.locator('#expense-payment-date').fill('2026-12-14')
 page.locator('#expense-payment-confirm').tap()
 expect(page.locator('#expense-payment-error')).to_contain_text('Saldo insuficiente')
 assert page.evaluate('[S.g[1].paymentState,S.wallets[0].balance]')==['scheduled',0]
 page.evaluate("S.wallets[0].balance=9000")
 page.locator('#expense-payment-confirm').tap()
 assert page.evaluate('[S.g[1].f,S.g[1].paymentState,S.wallets[0].balance,S.m[1].f]')==['2026-12-14','paid',0,'2026-12-13']
 print("PASS F02/03/11: obligation identity, no overdraft, exact amount, cash and service dates.")
 b.close()
