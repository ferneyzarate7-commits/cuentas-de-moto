"""Mi Moto: audit F05–F10 and F12 via mobile WebKit with synthetic local data."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

assets=Path(__file__).resolve().parents[1]/"public"
host="moto-121-audit-forms.test"
def route(r):
    u=urlsplit(r.request.url)
    f=assets/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not f.is_file() or not f.is_relative_to(assets): return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)

with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(430,"light")):
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.set_default_timeout(10000)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
        p.clock.set_fixed_time(datetime(2026,12,12,18,tzinfo=timezone.utc))
        p.route("**/*",route)
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto("https://"+host,timeout=60000)
        L=p.locator
        p.evaluate("""()=>{
          S.b.cat={Alfa:10000,Zulu:45000};
          S.b.archivedCategories={Zulu:{from:'2027-01'}};
          S.x={'2026-12-12':{otr:55000}};S.d=[];S.g=[];S.m=[];S.b.e=[];
          all();
        }""")
        p.evaluate("openExpense('personal')")
        L("#gc").select_option("Zulu")
        L("#gv").fill("35000")
        L("#gf").fill("")
        L("#addG").tap()
        assert p.evaluate("S.b.e.length")==0
        L("#gf").fill("2027-01-07")
        expect(L("#gc")).to_have_value("Zulu")
        assert L("#gc option:checked").is_disabled()
        L("#addG").tap()
        assert p.evaluate("S.b.e.length")==0
        L("#gc").select_option("Alfa")
        L("#addG").tap()
        assert p.evaluate("S.b.e[0].c")=="Alfa"

        L("nav [data-t=reg]").tap()
        L("#i_Didi").fill("43000")
        p.evaluate("MotoSettingsRedesign.open('apps')")
        L("summary").get_by_text("Agregar o quitar aplicación").tap()
        L("#apn").fill("App QA")
        L("#apa").tap()
        L("#settings-close").tap()
        expect(L("#i_Didi")).to_have_value("$43.000")
        assert p.evaluate("S.d.length")==0
        expect(L("#i_App\\ QA")).to_have_count(1)

        p.evaluate("MotoSettingsRedesign.open('costos')")
        L("#sg").fill("19999")
        L("#settings-close").tap()
        p.evaluate("openExpense('moto')")
        L("#gv").fill("9000")
        L("#addG").tap()
        assert p.evaluate("S.g.length")==1 and p.evaluate("S.s.galon")==16500
        p.evaluate("MotoSettingsRedesign.open('costos')")
        assert p.evaluate("positivePesos($('sg').value)")==19999
        L("#settings-save-costs").tap()
        assert p.evaluate("S.s.galon")==19999
        L("#sg").fill("22000")
        L("#settings-close").tap()
        p.evaluate("displayData({...S,s:{...S.s,galon:17000}})")
        p.evaluate("MotoSettingsRedesign.open('costos')")
        expect(L("#sg")).to_have_value("$17.000")
        L("#settings-close").tap()

        p.evaluate("showTab('res');renderRes()")
        L("#t-res").get_by_text("Ingresos por app",exact=True).tap()
        expect(L("#apps")).to_contain_text("Sin ingresos por app")
        expect(L("#apps")).to_contain_text("Otros ingresos")
        expect(L("#apps")).to_contain_text("$55.000")
        L("#moto-trigger").tap()
        L('button[data-moto-route="maintenance"]').tap()
        L('#moto-view-maintenance [data-moto-action="register"]').tap()
        L("#mcmp").select_option("Aceite de motor")
        L("#mint").fill("2890")
        L("#mmes").fill("5")
        L("#mcmp").select_option(index=1)
        L("#mcmp").select_option("Aceite de motor")
        expect(L("#mint")).to_have_value("2890")
        expect(L("#mmes")).to_have_value("5")
        p.evaluate("S.odo={value:2200,date:motoDay(),km:0};")
        L("#mkm").fill("2200")
        L("#mv").fill("25000")
        L("#addM").tap()
        assert p.evaluate("S.m.length")==1
        L("#mkm").fill("2200")
        L("#mv").fill("25000")
        L("#addM").tap()
        assert p.evaluate("S.m.length")==1
        p.once("dialog",lambda dialog:dialog.accept())
        L("#addM").tap()
        assert p.evaluate("S.m.length")==2
        assert p.evaluate("""()=>{
          S.m=[{id:1,c:'Aceite de motor',f:motoDay(),km:2000,int:2000}];
          return nextM().find(x=>x.c==='Aceite de motor')?.left;
        }""")==1800
        assert not errors,errors
        p.close()
        print(f"{width} {theme}: PASS")
