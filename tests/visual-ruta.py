"""Dark/light iPhone and portable smoke; only fictitious records and mock network."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/"public"
shots=os.getenv("MOTO_RUTA_SHOTS")
engine=os.getenv("MOTO_ENGINE","webkit")
host="visual-ruta.test"
auth="window.MotoCloud={currentUser:async()=>null};"
test_form="""DATOS DE LA MOTO
* Placa — AAA00B
* Marca y línea — Suzuki · Gixxer FI ABS
* Modelo y color — 2024 · Azul
OBLIGACIONES VEHICULARES 2027
* SOAT — Vence el 26/01/2027. Valor proyectado $370.000
* Tecnomecánica — Vence el 26/01/2027. Valor proyectado $240.000
* Impuesto vehicular — Vence el 20/02/2027. Reserva proyectada $190.000
"""
def check_box(page,selector):
    assert page.locator(selector).evaluate("e=>e.scrollWidth<=e.clientWidth+1"),(selector,page.viewport_size)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
def snap(page,name,width,theme):
    if shots and width==390 and theme=="dark":
        page.screenshot(path=Path(shots)/(name+".png"),animations="disabled")
with sync_playwright() as w:
    b=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    for width,theme in ((320,"dark"),(390,"dark"),(430,"dark"),(390,"light")):
        p=b.new_page(viewport={"width":width,"height":844},device_scale_factor=2,color_scheme=theme,
            timezone_id="America/Bogota",is_mobile=True,has_touch=True)
        p.clock.set_fixed_time(datetime(2026,12,7,16,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        def route(r):
            u=urlsplit(r.request.url); f=root/(u.path.lstrip("/") or "index.html")
            if u.netloc!=host or not f.is_file() or f.parent!=root: return r.abort()
            if f.name=="supabase.js": return r.fulfill(body=auth,content_type="application/javascript")
            r.fulfill(path=f)
        p.route("**/*",route)
        errors=[];p.on("pageerror",lambda error:errors.append(str(error)))
        p.goto("https://"+host)
        expect(p.locator("meta[name=release]")).to_have_attribute("content","moto-v1.25-reserva-neto-20261214")
        p.evaluate("""()=>{
          const td='2026-12-07';
          S.mo={marca:'Suzuki',linea:'Gixxer FI ABS',placa:'AAA00B',anio:'2024',color:'Azul',cilindraje:155,combustible:'Gasolina'};
          S.odo={value:42180,date:td,km:74};
          S.vehicleObligations=[{id:'s',name:'SOAT',date:'2027-01-26',amount:370000},{id:'t',name:'Tecnomecánica',date:'2027-01-26',amount:240000},{id:'i',name:'Impuesto vehicular',date:'2027-02-20',amount:190000}];
          S.d=[{id:1,f:td,app:'Didi',ing:86000,com:3000,day:1},{id:2,f:td,app:'Picap',ing:30000,com:1000,day:1},
          {id:3,f:'2026-12-05',app:'Didi',ing:125000,com:4000,day:1}];
          S.k={[td]:{km:74,h:4.5},'2026-12-05':{km:61,h:4}};
          S.x={[td]:{bon:7500,prop:2500}}; S.g=[{id:4,f:td,c:'Gasolina',v:15000,wallet:'nequi'}];
          S.b.cat={Mercado:300000,Internet:45000,Parqueadero:20000};S.b.payDays={Internet:10,Parqueadero:12};S.b.cycles={};
          S.b.e=[{id:5,f:td,c:'Mercado',v:15000,wallet:'nequi',budgetFixed:false}];
          S.m=[{id:6,f:'2026-11-20',c:'Aceite y filtro',km:40500,v:85000}];
          S.openingBalances={'2026-12':405400}; S.wallets=[{name:'Nequi',balance:270000},{name:'Didi',balance:165000},{name:'Efectivo',balance:183400}];
          buildBud();all();loadDay();
          window.routeBaseline=JSON.stringify(S);
        }""")
        expect(p.locator("#home-month-title")).to_have_text("Disponible")
        expect(p.locator("#in")).to_have_text("$618.000")
        p.locator("#balance-exact-open").tap()
        expect(p.locator("#balance-exact-lines dd").last).to_have_text("$618.400")
        p.keyboard.press("Escape")
        expect(p.locator("#balance-before")).to_have_text("$526.000")
        expected_gap=p.evaluate("""()=>{
          const d=iso(new Date()),m=d.slice(0,7),net=netForBudget(calc([m+'-01',d,1]));
          return approximateHomeCost(Math.max(0,monthPlan(m)-Math.round(net)));
        }""")
        expect(p.locator("#fixed-month-left b")).to_have_text(expected_gap)
        expect(p.locator("#finance-costs .home-operation-value")).to_have_text("$15.000")
        assert p.evaluate("()=>[approximateHomeCash(479200),approximateHomeCash(-479200),approximateHomeCost(479200)]") == [
            "$479.000","-$480.000","$480.000"]
        expect(p.locator("#home-journey-metrics")).to_have_text("74 Km | 4.5 Hr")
        check_box(p,"#t-ini")
        qr, moto, settings = [p.locator(x) for x in ("#cobrar-open", "#moto-trigger", "#settings-menu > summary")]
        boxes = [item.bounding_box() for item in (qr, moto, settings)]
        assert all(box and box["width"]>=44 and box["height"]>=44 for box in boxes), boxes
        assert all(a["x"]+a["width"] <= b["x"]+1 for a,b in zip(boxes,boxes[1:])), boxes
        assert max(box["y"]+box["height"]/2 for box in boxes)-min(box["y"]+box["height"]/2 for box in boxes)<=1, boxes
        assert qr.evaluate("el=>el.compareDocumentPosition(document.querySelector('#moto-trigger')) & Node.DOCUMENT_POSITION_FOLLOWING")
        qr.tap()
        expect(p.locator("#cobrar-qr")).to_be_visible()
        p.locator("#cobrar-close").tap()
        expect(p.locator("#cobrar-qr")).to_be_hidden()
        snap(p,"01-inicio",width,theme)
        p.locator("#wallet-toggle").tap()
        expect(p.locator("#ruta-wallet-sheet")).to_be_visible()
        assert p.locator("#wallet-summary b").count()==3
        widths=p.locator(".wallet-account").evaluate_all("n=>n.map(e=>[e.getBoundingClientRect().top,e.getBoundingClientRect().width])")
        assert len(widths)==3 and max(x[0] for x in widths)-min(x[0] for x in widths)<1,widths
        check_box(p,"#ruta-wallet-sheet")
        snap(p,"02-cuadre",width,theme)
        p.keyboard.press("Escape")
        expect(p.locator("#wallet-toggle")).to_be_focused()
        p.locator("#ruta-open-agenda").tap()
        expect(p.locator("#ruta-agenda-sheet tbody[data-week-start='2026-12-07'] th[scope=rowgroup]")).to_have_text("50")
        payment=p.locator("#ruta-agenda-sheet .agenda-due-entry:visible").first
        expect(payment).to_be_visible()
        assert payment.evaluate("""e=>{
            const midpoint=r=>(r.top+r.bottom)/2;
            const rect=s=>e.querySelector(s).getBoundingClientRect();
            const name=rect('.agenda-payment-name'), date=rect('.agenda-payment-date'),
                  amount=rect('.agenda-payment-amount'), check=rect('.agenda-pay-control');
            const lineCenter=(Math.min(name.top,date.top)+Math.max(name.bottom,date.bottom))/2;
            const svg=e.querySelector('.agenda-pay-control svg');
            const glyph=svg.querySelector('path').getBBox();
            const glyphCenter=midpoint(svg.getBoundingClientRect())+
                (glyph.y+glyph.height/2-12)*svg.getBoundingClientRect().height/24;
            return Math.abs(midpoint(amount)-midpoint(check))<=1 &&
                Math.abs(lineCenter-midpoint(check))<=1 &&
                Math.abs(glyphCenter-midpoint(check))<=1 &&
                amount.right<=check.left && check.width>=44 && check.height>=44;
        }""")
        snap(p,"03-agenda",width,theme)
        p.locator("#plan-payments").tap()
        expect(p.locator("#ruta-agenda-sheet")).to_be_hidden()
        expect(p.locator("nav [data-t=bud]")).to_have_attribute("aria-current","page")
        check_box(p,"#t-bud")
        snap(p,"04-presupuesto",width,theme)
        p.locator("#budget-daily-details > summary").tap()
        combined=p.locator("#budget-daily-goal").get_by_text("Gasolina y mtto por jornada",exact=True)
        expect(combined).to_be_visible()
        costs=p.evaluate("()=>{const g=dailyBudgetGoal(S.s,selectedBudgetMonth(),selectedBudgetMonth()===motoDay().slice(0,7)?goalCommissionForDay(motoDay()):null);return [g.fixed,g.operating,g.commissionCost,g.gross,g.fromJourney]}")
        labels=["Presupuesto personal por jornada","Gasolina y mtto por jornada","Comisiones de hoy" if costs[4] else "Comisión estimada"]
        for label, cost in zip(labels,costs):
            expected="$"+f"{cost:,}".replace(",",".")
            expect(p.locator("#budget-daily-goal .kv").filter(has_text=label).locator("b")).to_have_text(expected)
        assert sum(costs[:3]) == costs[3]
        assert p.evaluate("()=>[12800,77300,19650,78000,0].map(roundJourneyCost)") == [
            13000,78000,20000,78000,0]
        assert p.evaluate("()=>plannedJourneyTarget(roundJourneyCost(77300),1000,259.5,.15)") == {
            "km":133,"gross":133000,"operating":35000,"commissionCost":20000}
        assert p.evaluate("()=>MotoFixedGoal.pace('2026-12','2026-12-31',1546000,1546000,78000).target") == 1546000
        assert p.evaluate("()=>MotoFixedGoal.pace('2026-12','2026-12-02',1546000,0,78000).target") == 156000
        assert p.evaluate("""()=> {
            const settings={galon:12800,kmgal:100,mant:0};
            const month={ing:0,com:0,comb:0,mant:0};
            const empty={km:100,gs:0,ms:0,comb:0,mant:0};
            const project=(day,today)=>MotoFixedGoal.generateToday(day,78000,month,today,settings,0,roundJourneyCost);
            return [project('2026-12-07',empty).amount,
                project('2026-12-07',{...empty,gs:12800,fuelRecorded:true}).amount,
                project('2026-12-08',empty),project('2026-12-06',empty)];
        }""") == [91000,90800,None,None]
        expect(p.locator("#budget-daily-goal").get_by_text("Mantenimiento por jornada",exact=True)).to_have_count(0)
        check_box(p,"#budget-daily-goal")
        p.locator('nav [data-t="reg"]').tap()
        assert p.locator("#i_Didi").evaluate("e=>getComputedStyle(e).textAlign")== "center"
        expect(p.locator('#t-reg [data-work-switch="register"]')).to_have_text("Registrar jornada")
        expect(p.locator("#journey-app-title")).to_have_text("Ingresos por app")
        expect(p.locator("#journey-edit-date")).to_have_text("Editando jornada")
        assert p.locator("#f").input_value()=="2026-12-07"
        assert p.locator("#i_Didi").evaluate("e=>e.getBoundingClientRect().height>=44")
        primary=p.locator(".journey-primary-apps input")
        assert primary.evaluate_all("els=>els.map(e=>e.id)")==["i_Didi","i_Picap","i_inDrive"]
        rows=primary.evaluate_all("els=>els.map(e=>e.getBoundingClientRect().top)")
        assert max(rows)-min(rows)<1,rows
        more=p.locator("#toggle-journey-apps")
        expect(p.locator("#i_Uber")).to_be_hidden()
        more.tap()
        expect(p.locator("#i_Uber")).to_be_visible()
        expect(p.locator("#i_Yango")).to_be_visible()
        more.tap()
        expect(p.locator("#i_Yango")).to_be_hidden()
        check_box(p,"#journey-register")
        shift=p.locator("#shift-toggle")
        expect(shift).to_have_attribute("aria-expanded","false")
        snap(p,"05-ingresos",width,theme)
        shift.tap()
        expect(shift).to_have_attribute("aria-expanded","true")
        p.locator('#t-reg [data-work-switch="history"]').tap()
        expect(p.locator("#histI .ruta-history-hero")).to_be_visible()
        assert p.locator("#histI .journey-date time").evaluate_all("ns=>ns.every(n=>getComputedStyle(n.closest('td')).whiteSpace==='nowrap')")
        check_box(p,"#journey-history")
        snap(p,"06-historial",width,theme)
        p.locator('nav [data-t="gas"]').tap()
        expect(p.locator("#dictate-expense")).to_have_attribute("aria-expanded","false")
        snap(p,"07-gastos",width,theme)
        p.locator('#t-gas [data-work-switch="history"]').tap()
        check_box(p,"#expense-history")
        snap(p,"08-movimientos",width,theme)
        p.locator('nav [data-t="res"]').tap()
        expect(p.locator("#finance-rates .tile")).to_have_count(2)
        p.locator("#ievo").evaluate("e=>e.closest('details').open=true")
        expect(p.locator("#ruta-trend-graphic .ruta-day-number")).to_be_visible()
        check_box(p,"#t-res")
        snap(p,"09-finanzas",width,theme)
        p.locator("#moto-trigger").tap()
        expect(p.locator("#moto-summary-dates .d-row")).to_have_count(3)
        snap(p,"10-mi-moto",width,theme)
        p.locator('[data-moto-route="maintenance"]').tap()
        expect(p.locator("#moto-feature-service")).to_be_visible()
        snap(p,"11-mantenimiento",width,theme)
        p.locator('[data-moto-route="profile"]').tap()
        expect(p.locator("#moto-profile-data")).to_be_visible()
        p.locator(".official-lookups").evaluate("e=>e.open=true")
        p.locator("#vehicle-form-text").fill(test_form)
        expect(p.locator("#ruta-form-summary")).to_be_visible()
        expect(p.locator("#ruta-form-summary li")).to_have_count(3)
        assert p.evaluate("JSON.stringify(S)===window.routeBaseline")
        check_box(p,"#moto-panel")
        snap(p,"12-ficha",width,theme)
        p.keyboard.press("Escape")
        p.locator("#settings-menu > summary").tap()
        expect(p.locator("#settings-dialog")).to_be_visible()
        snap(p,"13-ajustes",width,theme)
        for route_key in ("cuenta","costos","metas","apps","categorias","respaldo","limpiar"):
            p.locator(f'#settings-dialog .d-row[data-settings-route="{route_key}"]').tap()
            assert p.locator("#settings-dialog :focus").count()==1
            check_box(p,"#settings-dialog")
            p.locator("#settings-dialog .d-back").tap()
        version=p.locator("meta[name=app-version]").get_attribute("content")
        expect(p.locator('[data-settings-route="acerca"]')).to_contain_text("Versión "+version)
        p.locator('[data-settings-route="acerca"]').tap()
        expect(p.locator("#settings-title")).to_have_text("Acerca de esta aplicación")
        expect(p.locator("#settings-app-version")).to_have_text("Versión "+version)
        check_box(p,"#settings-dialog")
        p.locator("#settings-dialog .d-back").tap()
        expect(p.locator('[data-settings-route="acerca"]')).to_be_focused()
        p.keyboard.press("Escape")
        assert p.evaluate("JSON.stringify(S)===window.routeBaseline")
        p.locator('nav [data-t="reg"]').tap()
        p.locator('#t-reg [data-work-switch="register"]').tap()
        expect(p.locator("#journey-legacy-bonus")).to_contain_text("$10.000")
        assert p.locator("#xp,#xb").count()==0
        old_total=p.locator("#day-value").inner_text()
        save=p.locator("#addD")
        expect(save).to_have_attribute("data-save-state","saved")
        expect(save).to_be_disabled()
        gray=save.evaluate("el=>getComputedStyle(el).backgroundColor")
        km=p.locator("#km")
        km.fill("75")
        expect(save).to_have_attribute("data-save-state","pending")
        expect(save).to_be_enabled()
        expect(save).not_to_have_css("background-color",gray)
        km.fill("74")
        expect(save).to_have_attribute("data-save-state","saved")
        expect(save).to_be_disabled()
        save.scroll_into_view_if_needed()
        rect=save.bounding_box()
        before=p.evaluate("JSON.stringify([S,document.querySelector('#msg')?.textContent])")
        p.touchscreen.tap(rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2)
        save.evaluate("e=>e.onclick()")
        assert p.evaluate("JSON.stringify([S,document.querySelector('#msg')?.textContent])")==before
        assert p.evaluate("S.x['2026-12-07'].bon===7500 && S.x['2026-12-07'].prop===2500")
        assert p.locator("#day-value").inner_text()==old_total
        didi=p.locator("#i_Didi")
        didi.tap()
        bar=p.locator("#bonus-inline")
        expect(bar).to_be_visible()
        p.locator("#bonus-toggle").tap()
        p.locator('[data-bonus-kind="weekly"]').tap()
        expect(save).to_have_attribute("data-save-state","saved")
        p.locator("#bonus-amount").fill("8000")
        p.locator("#bonus-included").check()
        p.locator("#bonus-done").tap()
        expect(bar).to_be_hidden()
        expect(save).to_have_attribute("data-save-state","pending")
        assert p.evaluate("!S.d.find(e=>e.id===1).appBonuses")
        expect(p.locator('[data-bonus-app="Didi"]')).to_have_text("Bono semanal · $8.000")
        expect(p.locator("#day-value")).to_have_text(old_total)
        didi.tap()
        p.locator("#bonus-toggle").tap()
        p.locator('[data-bonus-kind="daily"]').tap()
        p.locator("#bonus-amount").fill("5500")
        p.locator("#bonus-done").tap()
        p.locator("#addD").tap()
        assert p.evaluate("""()=> {
          const d=S.d.find(e=>e.f==='2026-12-07'&&e.app==='Didi');
          const c=calc(['2026-12-07','2026-12-07',1]);
          return d.ing===91500&&d.com===3000&&d.appBonuses.length===2&&c.bonus===23500;
        }""")
        expect(save).to_have_attribute("data-save-state","saved")
        expect(save).to_be_disabled()
        expect(save).to_have_css("background-color",gray)
        expect(p.locator("#day-value")).to_have_text("$131.500")
        p.evaluate("loadDay()")
        expect(didi).to_have_value("$86.000")
        more=p.locator("#toggle-journey-apps")
        more.tap()
        p.locator("#i_Uber").fill("5000")
        more.tap()
        expect(p.locator("#i_Uber")).to_be_hidden()
        p.locator("#addD").tap()
        assert p.evaluate("S.d.some(e=>e.f==='2026-12-07' && e.app==='Uber' && e.ing===5000)")
        p.evaluate("loadDay()")
        expect(more).to_have_attribute("aria-expanded","true")
        expect(p.locator("#i_Uber")).to_have_value("$5.000")
        expect(p.locator("#day-value")).to_have_text("$136.500")

        # A weekly payout can be the only income on its cash date.
        p.evaluate("""()=>{
          S.s.cm={...S.s.cm,Picap:'fix'};S.s.cf={...S.s.cf,Picap:4000};
          selectJourneyDate('2026-12-06',{fromHistory:true});
        }""")
        picap=p.locator("#i_Picap")
        picap.tap()
        expect(bar).to_be_visible()
        expect(p.locator("#bonus-toggle")).to_have_text("+ Bono · Picap")
        expect(p.locator("#bonus-panel")).to_be_hidden()
        check_box(p,"#bonus-inline")
        snap(p,"09-bono-inline-cerrado",width,theme)
        assert bar.evaluate("""e=> {
          const top=e.getBoundingClientRect().top;
          const end=document.querySelector('#toggle-journey-apps').getBoundingClientRect().bottom;
          return getComputedStyle(e).position==='static' && top>=end &&
            document.querySelector('.journey-app-card').contains(e);
        }""")
        p.locator("#i_inDrive").tap()
        expect(p.locator("#bonus-toggle")).to_have_text("+ Bono · inDrive")
        p.locator("#km").tap()
        expect(bar).to_be_hidden()
        picap.tap()
        p.locator("#bonus-toggle").tap()
        p.locator('[data-bonus-kind="weekly"]').tap()
        p.locator("#bonus-amount").fill("8000")
        check_box(p,"#bonus-inline")
        snap(p,"10-bono-inline-abierto",width,theme)
        p.locator("#bonus-included").check()
        p.locator("#bonus-done").tap()
        expect(p.locator("#bonus-error")).to_contain_text("no puede superar el ingreso")
        p.locator("#bonus-included").uncheck()
        p.locator("#bonus-done").tap()
        p.locator("#addD").tap()
        assert p.evaluate("""()=>{
          const d=S.d.find(e=>e.f==='2026-12-06'&&e.app==='Picap');
          const row=journeyHistoryRows().find(e=>e.date==='2026-12-06');
          return d.ing===8000&&d.com===0&&d.appBonuses[0].kind==='weekly'&&row.net===8000;
        }""")
        assert not errors,errors
        print(engine,width,theme,"5 tabs + modal flows, preservation of current records",flush=True)
        p.close()
    b.close()
