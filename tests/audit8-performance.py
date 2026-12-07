"""Compare baseline and candidate finance, payment, history output and benchmark ISO work."""
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
import json, os, statistics, hashlib
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
baseline=Path(os.getenv("MOTO_BASELINE",str(root.parent/"moto-audit-r11")))
engine=os.getenv("MOTO_ENGINE","webkit")
fixture="""(n)=>{
 const base=Date.UTC(2026,11,7), d=i=>new Date(base-i*86400000).toISOString().slice(0,10);
 const names=Array.from({length:36},(_,i)=>'Categoría '+i);
 S.b.cat=Object.fromEntries(names.map((x,i)=>[x,60000+i*1000]));
 S.b.payDays=Object.fromEntries(names.slice(0,30).map((x,i)=>[x,(i%25)+1]));
 S.b.cycles=Object.fromEntries(names.slice(30).map((x,i)=>[x,{days:21+i*4,start:d(420)}]));
 S.b.monthlyCat={[d(0).slice(0,7)]:{[names[0]]:330000}};
 S.s.cm={Didi:'fix',Picap:'pct'};S.s.cf={Didi:3300}; S.s.com={Didi:11,Picap:9.5};
 S.s.gmode='real';S.s.mmode='calc';S.s.fmode='calc';S.s.fijos=1200000;
 S.d=Array.from({length:n},(_,i)=>({id:i+1,f:d(i>>2),app:['Didi','Didi','Picap','Picap'][i%4],
   ing:10000+(i%14)*5023,com:i%19===0?1350:null,km:i%3?0:2.25,h:i%3?0:.45,day:1}));
 S.g=Array.from({length:n},(_,i)=>({id:100000+i,f:d((i>>1)-(i%211===0?4:0)),v:1050+i%300,c:['Gasolina','Mantenimiento','Parqueadero ocasional'][i%3],
  ...(i%23===0?{paymentState:i%2?'scheduled':'legacy-debit'}:{})}));
 S.b.e=Array.from({length:n},(_,i)=>({id:200000+i,f:d((i>>2)-(i%321===0?4:0)),v:1050+i%500,c:names[(i*13)%names.length],
  ...(i%9===0?{budgetMonth:d((i>>2)+31).slice(0,7)}:{}),
  ...(i%3===0?{budgetFixed:Boolean(i%2)}:{}),...(i%37===0?{paymentState:i%2?'scheduled':'legacy-debit'}:{})}));
 S.k=Object.fromEntries(Array.from({length:Math.ceil(n/4)},(_,i)=>[d(i),{km:40+i%55,h:2.5+i%6}]));
 S.x=Object.fromEntries(Array.from({length:Math.ceil(n/20)},(_,i)=>[d(i*5),{bon:i%13?5000:0,prop:i%7?0:8000,otr:i%2?550:0}]));
 S.vehicleObligations=[{id:'a',name:'SOAT',date:'2027-01-08',amount:330000},{id:'b',name:'Impuesto',date:'2027-02-01',amount:100000}];
 S.b.occurrenceMarks=S.b.e.filter((e,i)=>i%36===19).slice(0,120).map(e=>({kind:'cycle',name:e.c,date:e.f,paidAt:e.f,amount:e.v,expenseId:e.id}));
 S.b.paidOutside=names.slice(1,26).map((name,i)=>({name,month:d(i*12).slice(0,7),amount:1100}));
 S.openingBalances={'2026-01':222222};
 const r=[d(26),d(0),27], selected=new Set([d(0),d(7),d(21)]); const mov=[];
 const snapshot=JSON.stringify(S);
 const calcHistory=[calc(r,undefined,mov),calc(r,selected),calc(['0000-01-01',d(0),1]),mov,openingBalance('2026-12')];
 const dayChart=evo(14);renderWeekdayProfit(r);
 renderNextPayment(new Date(),300000);
 const paidHtml=$('next-payment').innerHTML;
 const today=new Date();
 const pending=[nextBudgetPayment(today),nextBudgetPayment(today,'2026-12')];
 const proof={calcHistory,dayChart,weekday:$('weekday-profit').innerHTML,paidHtml,pending};
 if(JSON.stringify(S)!==snapshot)throw Error('Financial calculations mutated input');
 // Mutation freshness: a new expense must change cash immediately, without stale buckets.
 const old=calc([d(0),d(0),1]).cashMovement;
 S.b.e.push({id:999999,f:d(0),c:names[0],v:7123});
 if(calc([d(0),d(0),1]).cashMovement!==old-7123)throw Error('Stale read after edit');
 return proof;
}"""
bench="""()=>{
 const r=['2026-11-10','2026-12-07',28];
 const runs={finance:[],agenda:[],panelPagos:[]};
 const cases={
  finance:()=>{evo(14);renderWeekdayProfit(r)},
  agenda:()=>nextBudgetPayment(new Date()),
  panelPagos:()=>renderNextPayment(new Date(),300000)
 };
 for(const f of Object.values(cases))for(let i=0;i<3;i++)f();
 for(const [key,f] of Object.entries(cases))for(let i=0;i<15;i++){const t=performance.now();f();runs[key].push(performance.now()-t);}
 const counter=validISODate;let dates=0;
 validISODate=(...args)=>{dates++;return counter(...args)};
 try {
   cases.finance();runs.fechaFinanzas=dates;
   dates=0;cases.agenda();runs.fechaAgenda=dates;
 } finally {validISODate=counter;}
 return runs;
}"""
def attach(b, public):
    page=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,color_scheme="dark",
        timezone_id="America/Bogota",device_scale_factor=2)
    page.clock.set_fixed_time(datetime(2026,12,7,15,tzinfo=timezone.utc))
    def serve(r):
        u=urlsplit(r.request.url);f=public/(u.path.lstrip("/") or "index.html")
        if u.netloc!="moto-performance.test" or f.parent!=public or not f.is_file():return r.abort()
        if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
        r.fulfill(path=f)
    page.route("**/*",serve);page.goto("https://moto-performance.test/")
    return page
with sync_playwright() as w:
    b=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    output={}
    for size in (160,4000):
        proof=[];times=[];pages=[]
        for project in [baseline,root]:
            p=attach(b,project/"public");pages.append(p)
            proof.append(p.evaluate(fixture,size))
        assert proof[0]==proof[1], [k for k in proof[0] if proof[0][k]!=proof[1][k]]
        for p in pages:
            m=p.evaluate(bench)
            times.append({k:round(statistics.median(v),3) if isinstance(v,list) else v for k,v in m.items()})
            p.close()
        digest=hashlib.sha256(json.dumps(proof[0],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        output[size]={"base":times[0],"candidate":times[1],"sha256":digest}
        if size==4000:
            assert times[1]["fechaFinanzas"]<times[0]["fechaFinanzas"]
            assert times[1]["fechaAgenda"]<times[0]["fechaAgenda"]
    print(json.dumps({"engine":engine,"cohorts":output},indent=2),flush=True)
    b.close()
