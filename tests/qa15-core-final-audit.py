"""Local synthetic regressions: real journeys, atomic settings, quotes, ficha and restore."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os
from playwright.sync_api import expect, sync_playwright

assets=Path(__file__).resolve().parents[1]/"public"
host="moto-core-audit.test"
with sync_playwright() as w:
    chromium=os.environ.get("CHROMIUM")
    browser=w.chromium.launch(executable_path=chromium) if chromium else w.webkit.launch()
    p=browser.new_page(viewport={"width":402,"height":790},is_mobile=True,has_touch=True,timezone_id="America/Bogota",color_scheme="dark")
    p.clock.set_fixed_time(datetime(2026,12,11,16,tzinfo=timezone.utc))
    def route(r):
        u=urlsplit(r.request.url)
        f=assets/(u.path[1:] or "index.html")
        return r.fulfill(path=f) if u.netloc==host and f.parent==assets and f.is_file() else r.abort()
    p.set_default_timeout(5000)
    p.route("**/*",route)
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("dialog",lambda d:d.accept())
    p.goto("http://"+host)
    p.locator('nav [data-t=reg]').tap()
    expect(p.locator("#f")).to_have_attribute("max","2026-12-11")
    p.evaluate("""()=>{selectJourneyDate('2026-12-12');}""")
    p.locator("#i_Didi").fill("100000")
    p.locator("#addD").tap()
    expect(p.locator("#msg")).to_contain_text("No puedes registrar jornadas futuras")
    assert p.evaluate("S.d.length")==0 and p.evaluate("!S.k['2026-12-12']")
    p.evaluate("""()=>{S.d=[{id:100,f:'2026-12-11',app:'Didi',ing:15000,com:0,day:1},
                            {id:101,f:'2026-12-12',app:'Didi',ing:100000,com:0,day:1}];
      S.k={'2026-12-11':{km:20,h:2},'2026-12-12':{km:120,h:8}};
      S.x={'2026-12-09':{bon:8000},'2026-12-10':{otr:5000},'2026-12-12':{bon:5000}};
      renderJ();
    }""")
    assert p.evaluate("""()=>{const x=calc(['2026-12-11','2026-12-13']);return [x.ing,x.km,x.h]}""")==[15000,20,2]
    assert p.evaluate("""()=>missingDays(['2026-12-09','2026-12-13']).map(x=>x.f)""")==["2026-12-10"]
    assert p.locator("#histI").get_by_text("Programada").count()==1
    assert p.evaluate("S.d.some(x=>x.id===101)&&S.k['2026-12-12'].km===120")
    p.evaluate("""()=>{ S.d=[{id:102,f:'2026-12-11',app:'Didi',ing:30000}]; S.k={};S.x={};setOdometer(35000);
       save({requireLocal:true});resetUndoBaseline();all();
       window.rejectStorage=()=>{const store=Storage.prototype.setItem;
         window.allowStorage=()=>{Storage.prototype.setItem=store;};
         Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};};
       window.testSnapshot=()=>[JSON.stringify(S),lastSavedSnapshot,undoExpiresAt,dirty];
    }""")
    before=p.evaluate("testSnapshot()")
    p.locator('summary.settings-trigger').tap()
    p.locator("[data-settings-route=costos]").tap()
    p.locator("#sg").fill("18000")
    p.evaluate("rejectStorage()")
    p.locator("#settings-save-costs").tap()
    expect(p.locator("#settings-costos-storage-error")).to_be_visible()
    expect(p.locator("#sg")).to_have_value("$18.000")
    assert p.evaluate("testSnapshot()")==before
    assert p.evaluate("S.d[0].com===undefined")
    p.evaluate("allowStorage()")
    p.locator("#settings-save-costs").tap()
    expect(p.locator("#settings-costos-storage-error")).to_be_hidden()
    assert p.evaluate("S.s.galon===18000 && S.d[0].com===undefined")
    p.locator('#settings-close').tap()
    p.locator("#moto-trigger").tap()
    p.locator("[data-moto-action=odometer]").tap()
    p.locator("#mk").fill("35.150")
    before=p.evaluate("testSnapshot()")
    p.evaluate("rejectStorage()")
    p.locator("#mfs").tap()
    expect(p.locator("#moto-ficha-save-error")).to_be_visible()
    expect(p.locator("#mk")).to_have_value("35.150")
    assert p.evaluate("testSnapshot()")==before and p.evaluate("odometerValue()")==35000
    p.evaluate("allowStorage()")
    p.locator("#mfs").tap()
    expect(p.locator("#moto-ficha-save-error")).to_be_hidden()
    assert p.evaluate("odometerValue()")==35150
    p.locator("[data-moto-route=maintenance]").tap()
    p.get_by_text("Repuestos y precios",exact=True).tap()
    p.locator(".part-editor > summary").tap()
    for invalid in ("-25.000","25.000,50","25..000"):
        p.locator("#pr1").fill(invalid)
        p.locator("#addP").tap()
        expect(p.locator("#pr1")).to_have_attribute("aria-invalid","true")
        expect(p.locator("#pr1")).to_have_value(invalid)
    p.locator("#pr1").fill("25.000")
    part=p.locator("#pcc").input_value()
    p.locator("#addP").tap()
    assert p.evaluate("(part)=>S.pc[part].rmin",part)==25000
    assert p.evaluate(r"""()=>{const m={placa:'ABC12D',color:'Azul',combustible:'Gasolina',servicio:'Particular'};
         const form=vehicleFormFields(m).filter(([,value])=>value).map(([label,value])=>label+' — '+value).join('\n')+
            '\nOBLIGACIONES VEHICULARES 2027\nSOAT — $350.000';
         const out=parseVehicleForm(form,{},OBL,OK).mo;
         const legacy=parseVehicleForm(form.replaceAll('· ',''),{},OBL,OK).mo;
         return [out,legacy].every(o=>o.color==='Azul'&&o.combustible==='Gasolina'&&o.servicio==='Particular'&&!o.anio&&!o.cilindraje&&!o.estado);
    }""")
    p.evaluate("closeMotoPanel()")
    before=p.evaluate("JSON.stringify(S)")
    for fields in ({"k":{"2026-12-11":{"km":"no es un número","h":999}}},
                   {"k":{"2026-12-11":{"shifts":[["08:00","50:00"]]}}},
                   {"x":{"2026-12-11":{"bon":-2500}}}):
        p.evaluate("""fields=>{const data={...S,...fields};$('imp').value=JSON.stringify(data);$('impb').click();}""",fields)
        assert "inválido" in p.locator("#backup-import-status").text_content()
        assert p.evaluate("JSON.stringify(S)")==before
    p.evaluate("""()=>{const data={...S,k:{'2026-12-11':{km:'12.5',h:'5',shifts:[['08:00','13:00']]}},x:{'2026-12-11':{bon:'8000'}}};
      $('imp').value=JSON.stringify(data);$('impb').click();
    }""")
    assert "restaur" in p.locator("#backup-import-status").text_content().lower()
    assert p.evaluate("Number(S.k['2026-12-11'].h)===5 && Number(S.x['2026-12-11'].bon)===8000")
    assert not errors,errors
    browser.close()
print("PASS: future journeys, missing metrics, atomic settings and odometer, strict quotes, vehicle form, backup schema")
