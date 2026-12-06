from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import json,os
out=Path(__file__).resolve().parent
root=out.parent/"public"
host="moto-audit06.test"
engine=os.environ.get("ENGINE","webkit")
dark=os.environ.get("THEME","dark")
width=int(os.environ.get("WIDTH","390"))
def route(req):
 u=urlsplit(req.request.url)
 path=root/(u.path[1:] or "index.html")
 if u.netloc==host and path.is_file() and path.parent==root: return req.fulfill(path=path)
 return req.abort()
def seed(p):
 p.evaluate("""()=>{
  S.b.cat={Internet:120000,Comida:180000,Arriendo:700000,Gas:35000,Luz:95000,Transporte:140000,Salud:50000,Estudio:100000};
  S.b.payDays={Internet:5,Arriendo:1,Luz:22,Gas:15};S.b.cycles={};S.b.planHistory={};
  S.b.monthlyCat={'2026-12':{Internet:100000,Comida:150000},'2027-01':{Internet:200000,Comida:300000,Arriendo:900000}};
  S.b.e=[{id:101,f:'2026-12-06',c:'Comida',v:80000,n:'Mercado de prueba',wallet:'nequi'},
    {id:102,f:'2026-12-06',c:'Internet',v:120000,n:'Pago anticipado',budgetMonth:'2027-01'},
    {id:103,f:'2026-12-03',c:'Gas',v:35000,n:'Pago del mes'}];
  S.b.credits=[]; S.b.paidOutside=[];S.b.occurrenceMarks=[];S.openingBalances={'2026-12':175000};
  S.s.dias=20;S.s.gmode=S.s.mmode=S.s.fmode='real';
  S.d=[{id:20,f:'2026-12-01',app:'Didi',ing:180000,com:10000,day:1},
       {id:21,f:'2026-12-06',app:'Didi',ing:160000,com:12000,day:1},
       {id:22,f:'2026-11-01',app:'Didi',ing:82000,com:12000,day:1},
       {id:23,f:'2026-12-06',app:'Picap',ing:96500,com:11000,day:1}];
  S.x={'2026-12-06':{bon:20000,prop:3500,otr:0}};
  S.k={'2026-12-06':{km:145,h:7.25},'2026-12-01':{km:90,h:5}};
  S.g=[{id:45,f:'2026-12-06',c:'Gasolina',v:16000,d:'Prueba'},
       {id:46,f:'2026-12-06',c:'Mantenimiento',v:6500,d:'Prueba'}];
  S.wallets=[{name:'Nequi',balance:300000},{name:'Efectivo',balance:125000},{name:'Didi',balance:96000}];
  S.vehicleObligations=[{id:'audit',date:'2027-01-25',name:'SOAT',amount:360000}];
  all();
 }""")
with sync_playwright() as pw:
 b=pw.webkit.launch() if engine=="webkit" else pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
 def page(day=6):
  p=b.new_page(viewport={"width":width,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True,color_scheme=dark,timezone_id="America/Bogota")
  p.set_default_timeout(6000);p.clock.set_fixed_time(datetime(2026,12,day,16,tzinfo=timezone.utc))
  p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
  p.route("**/*",route);p.goto("http://"+host); p.wait_for_function("typeof renderHist==='function' && !!S")
  return p
 p=page(); errs=[];p.on('pageerror',lambda e:errs.append(str(e)));seed(p)
 results={}
 p.locator("nav [data-t=res]").click()
 assert p.locator("#finance-rates").is_visible()
 s=p.evaluate("""()=>{
   let d=[];for(const id of ['hoy','ant']){document.querySelector('#chips [data-p='+id+']').click();d.push([$('finance-rates').innerText,$('month-comparison').innerText,$('finance-selected-period').textContent]);}
   document.querySelector('#chips [data-p=hoy]').click(); return d;
 }""")
 assert s[0][0]!=s[1][0] and s[0][1]==s[1][1] and "Hoy" in s[0][2] and "Mes anterior" in s[1][2],s
 results['F1_contexto_finanzas']=s
 p.locator("nav [data-t=bud]").click()
 goal=p.evaluate("""()=>{
   const a=monthPlan('2026-12'),b=monthPlan('2027-01');$('bm').value='2027-01';renderBud();
   return [a,b,$('budget-totals').textContent,$('budget-daily-goal').textContent,dailyBudgetGoal().budget];
 }""")
 assert goal[0]!=goal[1] and goal[0]==goal[-1] and "$1.820.000" in goal[3] and "$160.000" in goal[3],goal
 assert p.locator("#budget-goal-month").text_content()=="· enero"
 p.evaluate("""()=>{
   $('bm').value='2026-12';renderBud();
   if(!$('budget-daily-summary').textContent.includes('$121.000'))throw Error('wrong December goal');
   $('bm').value='2027-01';renderBud();
   const original=S.s.goalMaximum, priorDays=S.s.dias;
   $('goal-maximum').value='$150.000';$('budget-goal-form').dispatchEvent(new Event('submit',{cancelable:true}));
   if(S.s.goalMaximum!==original)throw Error('January minimum not enforced');
   const set=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw Error('Synthetic quota');};
   $('goal-maximum').value='$250.000';$('budget-goal-form').dispatchEvent(new Event('submit',{cancelable:true}));
   Storage.prototype.setItem=set;
   if(S.s.goalMaximum!==original||S.s.dias!==priorDays||$('goal-maximum').value!=='$250.000')throw Error('failed save not rolled back');
 }""")
 assert p.locator("#budget-daily-summary").evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
 results['F2_meta_otro_mes']=goal
 results['V_presupuesto_posicion']=p.evaluate("""()=>{const y=id=>$(id).getBoundingClientRect().top;
    return {alto:innerHeight,selector:y('bm'),atajo:y('budget-expense-history'),total:y('budget-totals')};}""")
 assert results['V_presupuesto_posicion']['atajo']<500
 p.locator("#budget-expense-history").click()
 assert p.locator("#gfm").input_value()=="2027-01"
 assert p.locator("#hist time").get_attribute("datetime")=="2026-12-06"
 results['control_filtro_cruzado']=p.locator("#hist").inner_text()
 p.evaluate("""()=>{const target=S.b.e.find(e=>e.id===101);openExpense('personal',target);}""")
 bal=p.locator("#category-balance").text_content()
 assert 'Disponible hoy' in bal and 'Disponible si guardas' in bal and bal.count('70.000')==2,bal
 p.locator("#gv").fill("100000")
 after=p.locator("#category-balance").text_content()
 assert '70.000' in after and '50.000' in after,after
 p.locator("#gv").fill("50000")
 assert "100.000" in p.locator("#category-balance").inner_text()
 p.locator("#gc").select_option("Internet")
 assert 'diciembre' in p.locator("#category-balance").inner_text() and "150.000" in p.locator("#category-balance").inner_text()
 p.locator("#expense-budget-next").check()
 assert "30.000" in p.locator("#category-balance").inner_text()
 assert p.evaluate("S.b.e.find(x=>x.id===101).v===80000 && S.wallets[0].balance===300000")
 p.locator("#gv").fill("-800")
 assert "Disponible si guardas" not in p.locator("#category-balance").inner_text()
 p.evaluate("""()=>{
   S.b.e.push({id:320,f:'2026-12-07',c:'Comida',v:42000,paymentState:'scheduled'});
   showExpenseRecord('personal',S.b.e.at(-1));
 }""")
 scheduled=p.locator("#category-balance").inner_text()
 assert 'no se descuenta' in scheduled and 'Disponible si guardas' not in scheduled,scheduled
 p.evaluate("""()=>{
   S.b.e.push({id:321,f:'2026-12-06',scheduledFor:'2027-01-06',c:'Comida',v:42000,paymentState:'paid'});
   showExpenseRecord('personal',S.b.e.at(-1));
   if(!$('expense-budget-next').disabled || personalExpenseFormMonth()!=='2027-01')throw Error('scheduled budget not locked');
 }""")
 results['F3_disponible_en_edicion']=[bal,after,'Disponible actual: $70.000; disponible si guardas: $50.000']
 p.locator("nav [data-t=ini]").click()
 p.locator("#running-cost-open").click()
 res=p.evaluate("""()=>{let o=calc(homeSelectedPeriod());return [$('detail-body').innerText,o.eg,o.em,o.gs,o.ms,Math.max(0,o.eg-o.gs)+Math.max(0,o.em-o.ms)];}""")
 assert res[-1]==18100 and 'Falta separar' in res[0] and '$18.100' in res[0],res
 p.locator("#home-detail button",has_text="Cerrar").click()
 p.evaluate("S.g.find(x=>x.id===45).v=30000;renderIni();")
 p.locator("#running-cost-open").click()
 test=p.locator(".reserve-pending").inner_text()
 assert '12.350' in test and 'Gasolina $0' in test,test
 results['V_reserva']=res
 p.locator("#home-detail button",has_text="Cerrar").click()
 p.locator("#moto-trigger").click()
 p.locator(".moto-cta [data-moto-action=obligations]").click()
 assert p.locator("#vehicle-provision").is_visible()
 results['control_provision']=p.locator("#vehicle-provision").inner_text()
 p.locator("#moto-close").click()
 p.locator("nav [data-t=reg]").click()
 p.locator('#t-reg [data-work-switch=register]').click()
 results['control_montos_centrados']=p.locator("#i_Didi").evaluate("(e)=>getComputedStyle(e).textAlign")
 assert results['control_montos_centrados']=="center"
 assert not errs,errs
 p.close()
 p=page(31)
 value=p.evaluate("""()=>{
  S.s.gmode=S.s.mmode=S.s.fmode='real';S.d=[
   {id:1,f:'2026-12-30',app:'Didi',day:1,ing:100000,com:0},
   {id:2,f:'2026-12-31',app:'Didi',day:1,ing:50000,com:0},
   {id:3,f:'2026-11-30',app:'Didi',day:1,ing:90000,com:0}];
  S.g=[];S.x={};S.k={};S.b.e=[];
  return [monthlyComparison(new Date()).replace(/<[^>]+>/g,' '),calc(['2026-12-01','2026-12-31']).neta,calc(['2026-12-01','2026-12-30']).neta];
 }""")
 assert value[1:]==[150000,100000] and '100.000' in value[0] and '150.000' not in value[0] and 'mes anterior no tiene día 31' in value[0],value
 results['F4_cierre_dia_31']=value
 p.close()
 
 print(engine,width,dark,":",", ".join(results))
 b.close()
