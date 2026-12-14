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
 page.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc))
 page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
 page.route("**/*",route)
 page.goto("https://audit121-odo.test/")
 page.set_default_timeout(10000)
 page.evaluate("""()=>{S.g=[];S.b.cat={Internet:45000};S.b.payDays={Internet:20};S.b.cycles={};S.b.monthlyDueFrom='2026-12';
 S.b.e=[{id:402,f:'2026-12-28',c:'Internet',v:15000,n:'Abono programado',paymentState:'scheduled',budgetMonth:'2026-12',budgetFixed:true}];
 S.b.occurrenceMarks=[];S.b.paidOutside=[];S.vehicleObligations=[];S.d=[{id:77,f:'2026-12-13',app:'Didi',ing:88000,com:0,appBonuses:[{kind:'daily',amount:8000,included:false}]}];S.x={'2026-12-13':{bon:1000,prop:2000,otr:4000}};all();}""")
 assert page.evaluate("""()=>{const r=buildMonthlyReport('2026-12');return [r.find(x=>x[0]==='Saldo de presupuesto sin gasto registrado')[1],r.find(x=>x[0]==='Vencimientos por pagar del presupuesto')[1],r.find(x=>x[2]==='Ingreso').slice(4,7),r.find(x=>x[2]==='Ingreso adicional').slice(3,7),calc(['2026-12-01','2026-12-14']).ing,entryBonuses(S.d[0])[0].amount]}""")==[45000,45000,['Ingreso bruto','',88000],['','','',7000],95000,8000]
 page.get_by_role("button",name="Ver agenda",exact=True).tap()
 agenda=page.locator("#ruta-agenda-sheet")
 expect(agenda.locator('input[data-date="2026-12-20"][data-amount="30000"]')).to_be_visible()
 expect(agenda.locator('input[data-date="2026-12-28"][data-amount="15000"][data-id="402"]')).to_be_visible()
 expect(agenda.locator('tfoot')).to_contain_text('$45.000')
 page.once('dialog',lambda d:d.dismiss())
 agenda.locator('input[data-date="2026-12-20"]').tap()
 assert page.evaluate("S.b.paidOutside[0].partial && S.b.paidOutside[0].amount===30000")
 assert page.evaluate("S.b.e.length") == 1
 expect(agenda.locator('input[data-date="2026-12-20"]')).to_have_count(0)
 expect(agenda.locator('tfoot')).to_contain_text('$15.000')
 assert page.evaluate("budgetOpenDuesForReport('2026-12')")==15000
 assert page.evaluate("buildMonthlyReport('2026-12').find(x=>x[0]==='Saldo de presupuesto sin gasto registrado')[1]")==45000
 agenda.locator('input[data-id="402"]').tap()
 expect(page.locator('#expense-payment-dialog')).to_be_visible()
 page.locator('#expense-payment-confirm').tap()
 assert page.evaluate("S.b.e.length===1 && S.b.e[0].f==='2026-12-14' && S.b.e[0].scheduledFor==='2026-12-28'")
 assert page.evaluate("budgetOpenDuesForReport('2026-12')")==0
 assert page.evaluate("buildMonthlyReport('2026-12').find(x=>x[0]==='Saldo de presupuesto sin gasto registrado')[1]")==30000
 page.evaluate("""()=>{S.b.e=[{id:403,f:'2027-01-04',c:'Internet',v:15000,paymentState:'scheduled',budgetMonth:'2026-12',budgetFixed:true}];S.b.paidOutside=[];all();}""")
 assert page.evaluate("budgetOpenDuesForReport('2026-12')")==45000
 assert page.evaluate("budgetOpenDuesForReport('2027-01')")==45000
 assert page.evaluate("""()=>agendaCashCommitments(nextBudgetPayment(motoCivilDate())).filter(p=>p.name==='Internet'&&['2026-12-20','2027-01-04','2027-01-20'].includes(p.date)).map(p=>[p.date,p.amount])""")==[['2026-12-20',30000],['2027-01-04',15000],['2027-01-20',45000]]
 page.evaluate("""()=>{S.b.cat={Servicio:45000};S.b.payDays={};S.b.cycles={Servicio:{start:'2026-12-06',days:14}};S.b.e=[
 {id:501,f:'2026-12-28',c:'Servicio',v:15000,n:'Abono ciclo',paymentState:'scheduled',budgetMonth:'2026-12',budgetFixed:true}];
 S.b.occurrenceMarks=[];S.b.paidOutside=[];all();}""")
 assert page.evaluate("""()=>agendaCashCommitments(nextBudgetPayment(motoCivilDate(),'2026-12')).map(p=>[p.date,p.amount])""")==[['2026-12-06',45000],['2026-12-20',30000],['2026-12-28',15000]]
 page.evaluate("""()=>{S.b.e[0]={...S.b.e[0],f:'2026-12-14',scheduledFor:'2026-12-28',paymentState:'paid'};all();}""")
 assert page.evaluate("""()=>agendaCashCommitments(nextBudgetPayment(motoCivilDate(),'2026-12')).map(p=>[p.date,p.amount])""")==[['2026-12-06',45000],['2026-12-20',30000]]
 page.evaluate("""()=>{S.b.cat={Internet:45000};S.b.payDays={Internet:20};S.b.cycles={};S.b.occurrenceMarks=[];S.b.paidOutside=[];
 S.b.e=[{id:502,f:'2026-12-28',c:'Internet',v:15000,n:'Abono programado',paymentState:'scheduled',budgetMonth:'2026-12',budgetFixed:true}];all();save({requireLocal:true});}""")
 page.locator("nav [data-t=ini]").tap()
 page.get_by_role("button",name="Ver agenda",exact=True).tap()
 page.once('dialog',lambda d:d.dismiss())
 agenda.locator('input[data-date="2026-12-20"][data-amount="30000"]').tap()
 page.evaluate("S.b.e[0].v=5000;all();save({requireLocal:true})")
 page.once('dialog',lambda d:d.dismiss())
 agenda.locator('input[data-date="2026-12-20"][data-amount="10000"]').tap()
 tokens=page.evaluate("S.b.paidOutside.map(m=>m.markToken)")
 assert len(set(tokens))==2 and all(tokens)
 page.reload()
 assert page.evaluate("S.b.paidOutside.map(m=>m.markToken)")==tokens
 backup=page.evaluate("JSON.stringify(S)")
 page.on('dialog',lambda d:d.accept())
 page.evaluate("""backup=>{document.getElementById('imp').value=backup;document.getElementById('impb').click();}""",backup)
 expect(page.locator('#backup-import-status')).to_contain_text("restaur",ignore_case=True)
 assert page.evaluate("S.b.paidOutside.map(m=>m.markToken)")==tokens
 page.get_by_role("button",name="Ver agenda",exact=True).tap()
 agenda.locator('button[data-mark-token="'+str(tokens[1])+'"]').evaluate("e=>e.click()")
 assert page.evaluate("S.b.paidOutside.map(m=>m.markToken)")==tokens[:1]
 print("PASS F03/05/11: split agenda dates and actions, cross-month budget, external payment not in cash, unchanged CSV gross.")
 b.close()
