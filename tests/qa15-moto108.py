"""Mi Moto audit: chronological service, zero-cost record, and six symmetric cards."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

assets=Path(__file__).resolve().parents[1]/"public"
host="moto-108-audit.test"
def route(r):
    u=urlsplit(r.request.url)
    f=assets/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not f.is_file() or not f.is_relative_to(assets): return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)

with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,theme in ((320,"dark"),(390,"dark"),(402,"dark"),(430,"light")):
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,12,18,tzinfo=timezone.utc))
        p.route("**/*",route)
        errs=[]
        p.on("pageerror",lambda e:errs.append(str(e)))
        p.goto("https://"+host)
        p.evaluate("""()=>{
          S.odo={value:95000,date:'2026-12-12',km:0};S.mo={marca:'Suzuki',linea:'Gixxer 155 edición especial con un nombre largo',anio:'2024',color:'Azul navy',servicio:'Particular'};
          S.m=[{id:20,f:'2026-11-14',c:'Aceite de motor',km:95000,int:2000,v:20000},{id:90,f:'2026-12-04',c:'Aceite de motor',km:40000,int:2000,v:35000}];
          S.g=[];S.k={'2026-12-12':{km:120,h:5.5}};S.d=[{id:41,f:'2026-12-12',app:'DiDi',ing:123456789,com:2500,day:1}];
          S.vehicleObligations=[{id:'test-1',name:'Seguro para la moto con un nombre muy largo de prueba',date:'2026-12-18',amount:735000},{id:'test-2',name:'SOAT',date:'2026-12-24',amount:250000}];
          all(); save({requireLocal:true}); resetUndoBaseline();
        }""")
        assert p.evaluate("nextM().find(x=>x.c==='Aceite de motor').next")==42000
        cards=p.locator("#t-ini .home-card-grid :is(#imini > .tile:not(.jornada-tile), .home-operations > .home-operation)")
        expect(cards).to_have_count(6)
        p.evaluate("scheduleFit()")
        p.wait_for_timeout(100)
        boxes=cards.evaluate_all("""es=>es.map(e=>{
          const pos=el=>el.getBoundingClientRect().toJSON();
          const card=pos(e),title=pos(e.querySelector('h2')),num=pos(e.querySelector('.num,.home-operation-value'));
          const amount=e.querySelector('.amount-text')||e.querySelector('.home-operation-value');
          const r=document.createRange();r.selectNodeContents(amount);
          return {card,title,num,text:[...r.getClientRects()].map(z=>z.toJSON())};
        })""")
        near=lambda vals:max(vals)-min(vals)<=1
        assert near([x["card"]["width"] for x in boxes]) and near([x["card"]["height"] for x in boxes]),boxes
        assert near([x["title"]["top"]-x["card"]["top"] for x in boxes]),boxes
        # Responsive amounts use different font sizes; their shared guide is the line center.
        assert near([(x["num"]["top"]+x["num"]["bottom"])/2-x["card"]["top"] for x in boxes]),boxes
        assert all(x["title"]["bottom"]<=x["num"]["top"] for x in boxes),boxes
        for i in range(3): assert abs(boxes[i]["card"]["x"]-boxes[i+3]["card"]["x"])<=1
        for x in boxes:
            assert all(r["left"]>=x["card"]["left"]-.75 and r["right"]<=x["card"]["right"]+.75 for r in x["text"]),x
        expect(p.locator(".gross-rate")).to_have_count(2)
        p.locator(".expense-value-toggle").tap()
        expect(p.locator("#home-expense-details")).to_be_visible()
        p.locator(".expense-value-toggle").tap()
        p.locator("#moto-trigger").tap()
        expect(p.locator("#moto-summary-dates .d-row")).to_have_count(2)
        layout=p.locator("#moto-hero-title").evaluate("""e=>{
          const title=e.getBoundingClientRect(),art=e.parentElement.querySelector('svg').getBoundingClientRect();
          const panel=document.querySelector('#moto-panel');
          return title.right<=art.left+1 && panel.scrollWidth<=panel.clientWidth+1;
        }""")
        assert layout,width
        metric=p.locator(".moto-summary-metrics .moto-metric-card").evaluate_all("""es=>es.map(e=>{
          const card=e.getBoundingClientRect(),label=e.querySelector('.d-card-label').getBoundingClientRect(),num=e.querySelector('.d-metric').getBoundingClientRect();
          return [card.width,card.height,label.y,num.y];
        })""")
        assert all(abs(x-y)<=1 for x,y in zip(*metric)),metric
        p.locator('button[data-moto-route="maintenance"]').tap()
        p.locator('#moto-view-maintenance [data-moto-action="register"]').tap()
        p.locator("#mcmp").select_option("Aceite de motor")
        p.locator("#mf").fill("2026-12-12")
        p.locator("#mkm").fill("39000")
        p.locator("#mv").fill("0")
        p.locator("#mint").fill("2000")
        p.locator("#addM").tap()
        expect(p.locator("#mv")).to_have_attribute("aria-invalid","true")
        assert p.evaluate("S.m.length===2&&S.g.length===0")
        p.locator("#mpag").uncheck()
        before=p.evaluate("JSON.stringify(S)")
        p.once("dialog",lambda dialog:dialog.dismiss())
        p.locator("#addM").tap()
        assert p.evaluate("JSON.stringify(S)")==before
        p.once("dialog",lambda dialog:dialog.accept())
        p.locator("#addM").tap()
        assert p.evaluate("""()=>S.m.length===3&&S.g.length===0&&
          S.m.some(m=>m.km===95000)&&S.m.some(m=>m.km===40000)&&
          S.m.at(-1).v===0&&S.m.at(-1).g===0&&
          nextM().find(m=>m.c==='Aceite de motor').next===41000&&odometerValue()>=95000""")
        p.reload()
        assert p.evaluate("S.g.length===0&&S.m.at(-1).v===0&&nextM().some(m=>m.next===41000)")
        assert not errs,errs
        print(f"PASS Mi Moto {width} {theme}: 3×2 and aligned, latest chronologically, lower reading confirmed, zero-cost unlinked.",flush=True)
        p.close()
    browser.close()
