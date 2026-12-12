"""Use synthetic records to enforce one continuous canvas across the app."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="moto-canvas.test"
def serve(r):
    u=urlsplit(r.request.url)
    file=(root/(u.path.lstrip("/") or "index.html")).resolve()
    if u.hostname!=host or not file.is_file() or file.parent!=root:return r.abort()
    if file.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=file)

with sync_playwright() as w:
    b=w.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(430,"light")):
        p=b.new_page(viewport={"width":width,"height":874},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        p.clock.set_fixed_time(datetime(2026,12,30,16,tzinfo=timezone.utc))
        p.route("**/*",serve); errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto("https://"+host)
        p.evaluate("""()=>{
          const f='2026-12-30'; S.d=[{id:1,f,app:'Didi',ing:173000,com:5000,day:1}];
          S.k={[f]:{km:50,h:5}};S.g=[{id:2,f,c:'Gasolina',v:23000,wallet:'efectivo',d:'Ejemplo'}];
          S.b.cat={Agua:30000,Internet:45000,Comida:120000};S.b.payDays={Agua:21,Internet:31};
          S.wallets=[{name:'Efectivo',balance:90000},{name:'Ahorros',balance:10000}];
          S.vehicleObligations=[{id:'f1',name:'Obligación A',date:'2027-01-02',amount:300000},
            {id:'f2',name:'Obligación B',date:'2027-01-07',amount:200000}];
          S.wishlist={...MotoWishlistModel.empty(),items:[{id:'qa-wish',name:'Prueba de lista',price:250000,saved:0,priority:2}]};
          buildBud();all();loadDay();window.canvasData=JSON.stringify(S);
        }""")
        def tap(s):p.locator(s).first.tap()
        def close(s):
            p.keyboard.press("Escape")
            expect(p.locator(s)).to_be_hidden()
        def surface(s,strict=False):
            items=p.locator(s)
            assert items.count()>0,(theme,width,s)
            wrong=items.evaluate_all("""(els,strict)=>{
                const canvas=getComputedStyle(document.body).backgroundColor;
                return els.flatMap(e=>{
                  const s=getComputedStyle(e),same=s.backgroundColor===canvas,clear=s.backgroundColor==='rgba(0, 0, 0, 0)';
                  return s.backgroundImage==='none'&&(strict?clear:same||clear)?[]:[[e.id||e.className,s.backgroundColor,s.backgroundImage]];
                });
            }""",strict)
            assert not wrong,(theme,width,s,wrong)
        surface("#t-ini .hero,#home-fixed-progress,#ruta-payments,#home-payment-summary,.home-due-table th",False)
        groups=p.locator(".home-due-table tbody")
        assert groups.count()>=2
        assert p.locator(".home-due-table tbody + tbody tr:first-child td").first.evaluate("e=>parseFloat(getComputedStyle(e).borderTopWidth)>=2")
        tap("#home-fixed-progress > summary");tap("#fixed-calendar > summary")
        surface("#fixed-calendar-grid,#fixed-calendar-grid td,.fixed-calendar-period",True)
        tap("#ruta-open-agenda");expect(p.locator("#ruta-agenda-sheet")).to_be_visible()
        surface("#ruta-agenda-sheet,#ruta-agenda-sheet .ruta-sheet-head")
        surface("#ruta-agenda-sheet :is(.payment-week-panel,.paid-payments,.agenda-month-divider)",True)
        close("#ruta-agenda-sheet")
        for trigger,sheet,inner in (
            ("#wallet-toggle","#ruta-wallet-sheet","#wallet-summary .wallet-metric,#wallet-list .wallet-account"),
            ("#wishlist-open","#wishlist-dialog",".wishlist-funds,.wish-item"),
            ("#balance-exact-open","#balance-exact","#balance-exact-lines"),
            ("#cobrar-open","#cobrar-qr",".cobrar-tabs"),
        ):
            tap(trigger);expect(p.locator(sheet)).to_be_visible()
            surface(sheet)
            if sheet=="#wishlist-dialog":
                expect(p.locator(".wish-item")).to_have_count(1)
            surface(inner,True)
            close(sheet)
        # Form controls stay distinguishable; only the surrounding panels flatten.
        tap("nav [data-t=reg]");surface("#t-reg .card,#t-reg .journey-meta,#t-reg .work-toggle",True)
        assert p.locator("#i_Didi").evaluate("e=>getComputedStyle(e).backgroundColor!=='rgba(0, 0, 0, 0)'")
        tap("#t-reg [data-work-switch=history]")
        surface("#histI .ruta-history-hero",True);surface("#histI thead,#histI th")
        tap("nav [data-t=gas]");surface("#expense-register",True)
        tap("#t-gas [data-work-switch=history]");surface("#expense-filters > summary",True);surface("#hist thead,#hist th")
        tap("nav [data-t=res]");surface("#t-res .ruta-day-number",True)
        tap("#chips [data-p=cal]");tap("#chart-days")
        surface("#ruta-trend-graphic .ruta-column-chart",True)
        assert p.locator("#ruta-trend-graphic .ruta-gain").first.evaluate("e=>getComputedStyle(e).backgroundImage!=='none'")
        tap("nav [data-t=bud]");surface(".monthly-report-preview,.report-basis",True)
        tap("#moto-trigger");surface("#moto-panel")
        for key,inner in (("summary",".moto-metric-card,#moto-summary-reserve"),("maintenance","#moto-feature-service,.moto-disclosure"),("profile","#moto-ficha,#vehicle-profile .vehicle-grid")):
            tap('[data-moto-route="'+key+'"]');surface(inner,True)
        tap('[data-moto-route="summary"]');tap('[data-moto-action="obligations"]')
        surface(".moto-obligation-layout,.moto-obligation-totals",True)
        close("#moto-panel")
        tap("#settings-menu > summary");surface("#settings-dialog");surface('#settings-dialog [data-settings-route="cuenta"]',True)
        for key in ("cuenta","costos","metas","apps","categorias","respaldo","limpiar","acerca"):
            tap('#settings-dialog [data-settings-route="'+key+'"]')
            surface("#settings-dialog .d-settings-view:visible")
            tap("#settings-dialog .d-back")
        close("#settings-dialog")
        assert p.evaluate("JSON.stringify(S)===window.canvasData"),"visual audit changed app records"
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not errors,errors
        print(f"PASS {width} {theme}: Inicio, Agenda, calendario, Cuadre, Lista, QR, pestañas, Mi moto y Ajustes",flush=True)
        p.close()
    b.close()
