"""Atomic deletion and well-formed maintenance entries at a compact mobile width."""
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

public = Path(__file__).resolve().parents[1] / "public"
host = "moto-records-audit5.test"

def serve(route):
    url = urlsplit(route.request.url)
    file = public / (url.path[1:] or "index.html")
    if url.netloc != host or file.parent != public or not file.is_file():
        return route.abort()
    if file.name == "supabase.js":
        return route.fulfill(body="window.MotoCloud={currentUser:async()=>null};", content_type="text/javascript")
    return route.fulfill(path=file)

with sync_playwright() as p:
    browser = p.webkit.launch() if os.getenv("MOTO_ENGINE") == "webkit" else p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width":320,"height":814}, is_mobile=True, has_touch=True, color_scheme="dark", timezone_id="America/Bogota")
    page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    page.clock.set_fixed_time(datetime(2026,12,6,17,tzinfo=timezone.utc))
    page.route("**/*", serve)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("""
      window.fullRecordState=()=>JSON.stringify([S,odometerValue(),undoSnapshot,undoExpiresAt,lastSavedSnapshot]);
      window.disableStorage=()=>{
        window.realStorageWrite=window.realStorageWrite||Storage.prototype.setItem;
        Storage.prototype.setItem=function(){throw new DOMException('Prueba','QuotaExceededError');};
      };
      window.enableStorage=()=>{Storage.prototype.setItem=window.realStorageWrite;};
    """)
    page.goto("http://" + host)
    page.evaluate("""() => {
      const f=iso(new Date());setOdometer(35000);
      S.d=[{id:1,f,app:'Didi',ing:120000,com:3000,km:0,h:0,day:1}];
      S.k={[f]:{km:50,h:4.5}};S.x={[f]:{bon:3000,prop:0,otr:0}};
      commitOdometer();save();resetUndoBaseline();all();loadDay();
    }""")
    page.locator('nav [data-t=reg]').tap()
    page.locator("#i_Didi").fill("125000")
    before_draft=page.evaluate("journeyFormSnapshot()")
    before=page.evaluate("fullRecordState()")
    page.locator('#t-reg [data-work-switch=history]').tap()
    row=page.locator("#histI tbody tr")
    expect(row).to_have_count(1)
    page.evaluate("disableStorage()")
    row.locator("summary").tap()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#row-action-sheet").get_by_role("button",name="Borrar jornada").tap()
    expect(page.locator("#journey-delete-error")).to_contain_text("No se borró la jornada")
    expect(row).to_have_count(1)
    assert page.evaluate("fullRecordState()") == before
    assert page.evaluate("journeyFormSnapshot()") == before_draft
    assert page.evaluate("odometerValue()") == 35050
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#journey-delete-retry").tap()
    assert page.evaluate("fullRecordState()") == before
    page.evaluate("enableStorage()")
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#journey-delete-retry").tap()
    expect(page.locator("#journey-delete-recovery")).to_be_hidden()
    expect(row).to_have_count(0)
    assert page.evaluate("odometerValue()") == 35000
    assert page.evaluate("journeyFormSnapshot()") != before_draft
    page.reload()
    assert page.evaluate("S.d.length===0&&odometerValue()===35000")

    # The retry cannot target a remote edit that appeared since the original confirmation.
    page.evaluate("""() => {
      const f=iso(new Date());S.d=[{id:2,f,app:'Didi',ing:90000,com:0,km:0,h:0,day:1}];
      S.k={[f]:{km:22,h:2}};commitOdometer();save();all();loadDay();
    }""")
    page.locator('nav [data-t=reg]').tap()
    if not row.is_visible():
        page.locator('#t-reg [data-work-switch=history]').tap()
    page.evaluate("disableStorage()")
    row.locator("summary").tap()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#row-action-sheet").get_by_role("button",name="Borrar jornada").tap()
    expect(page.locator("#journey-delete-retry")).to_be_visible()
    page.evaluate("() => {enableStorage();S.d[0].ing=110000;}")
    page.locator("#journey-delete-retry").tap()
    expect(page.locator("#journey-delete-error")).to_contain_text("La jornada cambió")
    assert page.evaluate("S.d[0].ing") == 110000

    page.locator("#moto-trigger").tap()
    page.locator("[data-moto-route=maintenance]").tap()
    page.get_by_role("button",name="Registrar mantenimiento",exact=True).tap()
    page.locator("#mkm").fill("35.050")
    page.locator("#mv").fill("-25000")
    page.locator("#mint").fill("2.000")
    page.locator("#mmes").fill("1,5")
    page.locator("#mn").fill("Borrador local")
    before=page.evaluate("fullRecordState()")
    save=page.locator("#addM")
    save.tap()
    expect(page.locator("#mv")).to_have_attribute("aria-invalid","true")
    expect(page.locator("#mmes")).to_have_attribute("aria-invalid","true")
    expect(page.locator("#mkm")).to_have_value("35.050")
    expect(page.locator("#mv")).to_have_value("-25000")
    expect(page.locator("#mn")).to_have_value("Borrador local")
    assert page.evaluate("fullRecordState()") == before
    page.locator("#mv").fill("25.000")
    page.locator("#mmes").fill("")
    for malformed in ("2.00","-2","12abc"):
        page.locator("#mint").fill(malformed)
        save.tap()
        expect(page.locator("#mint")).to_have_attribute("aria-invalid","true")
        assert page.evaluate("fullRecordState()") == before
    page.locator("#mint").fill("2.000")
    page.evaluate("disableStorage()")
    save.tap()
    expect(page.locator("#maintenance-storage-error")).to_be_visible()
    expect(save).to_have_text("Reintentar guardado")
    expect(page.locator("#mn")).to_have_value("Borrador local")
    assert page.evaluate("fullRecordState()") == before
    page.evaluate("enableStorage()")
    save.tap()
    expect(page.locator("#maintenance-storage-error")).to_be_hidden()
    expect(page.locator("#mn")).to_have_value("")
    assert page.evaluate("[S.m.length,S.g.length, S.m[0].km, S.m[0].v, S.m[0].int, nextM()[0].next, odometerValue()]") == [1,1,35050,25000,2000,37050,35050]
    assert page.evaluate("S.g[0].v===25000&&S.g[0].id===S.m[0].id&&S.g[0].m===1")
    page.reload()
    assert page.evaluate("[S.m.length,S.g.length,nextM()[0].next,odometerValue()]") == [1,1,37050,35050]
    assert not errors, errors
    print("PASS: confirmed journey delete recovers atomically; strict maintenance formatting and single linked expense after retry (320px Dark).")
    browser.close()
