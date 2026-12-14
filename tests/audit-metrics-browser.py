"""Isolated Chromium smoke test. Set MOTO_CHROMIUM to a local browser binary."""
from pathlib import Path
from urllib.parse import urlparse
import csv
from datetime import datetime, timezone
import os
from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parents[1] / "public"
ORIGIN = "http://moto-metrics-test.local"
BROWSER = os.environ.get("MOTO_CHROMIUM")

with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=BROWSER, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 402, "height": 874}, timezone_id="America/Bogota")
    page.clock.set_fixed_time(datetime(2026,12,10,16,tzinfo=timezone.utc))
    errors = []
    page.on("pageerror", lambda e: (errors.append(str(e)), print("PAGE ERROR:", e, flush=True)))

    def route(req):
        parsed = urlparse(req.request.url)
        asset = STATIC / (parsed.path.lstrip("/") or "index.html")
        if req.request.url.startswith(ORIGIN + "/") and asset.parent == STATIC and asset.is_file():
            req.fulfill(path=asset)
        else:
            req.abort()

    page.route("**/*", route)
    page.goto(ORIGIN)
    page.evaluate("""() => {
      S.d=[];S.k={};S.x={};S.g=[];S.b.e=[];
      S.s.com={...S.s.com,Didi:15}; S.s.cm={...S.s.cm,Didi:"pct"};
      all(); showTab("reg");window.MotoTabs?.select("reg","form");loadDay();
    }""")

    page.locator("#i_Didi").fill("-100000")
    page.locator("#km").fill("75")
    page.locator("#h").fill("4,5")
    page.locator("#addD").click()
    assert page.evaluate("S.d.length") == 0
    page.locator("#i_Didi").fill("100000")
    page.locator("#addD").click()
    assert page.evaluate("S.d[0].com") == 15000
    page.evaluate("window.MotoTabs?.select('reg','history');renderJ()")
    assert "$85.000" in page.locator("#histI").inner_text()
    assert "4:30" in page.locator("#histI").inner_text()
    assert [t.upper() for t in page.locator("#histI thead th").all_inner_texts()[:4]] == ["FECHA", "INGRESO", "KM", "HR"]
    # Editing through the real row menu returns to the register pane with saved fields.
    row_menu = page.locator("#histI .journey-row-menu").first
    row_menu.locator("summary").click()
    page.locator("#row-action-sheet").get_by_role("button", name="Editar jornada").click()
    assert page.locator("#i_Didi").is_visible() and page.locator("#i_Didi").input_value() == "$100.000"
    print("PASS journey rejects negative income; stores applied fee, preserves fractional hours; row menu edits through the register pane")

    result = page.evaluate("""() => {
      S.d[0].com=null;delete S.d[0].comPolicy;
      const [legacy]=S.d;
      S.d.push({id:99,app:'Uber',f:legacy.f,ing:10000,km:0,h:0,com:null},
               {id:100,app:'Uber',f:legacy.f,ing:20000,km:0,h:0,com:null});
      S.s.cm.Uber='fix'; S.s.cf={...S.s.cf,Uber:3000};
      renderCom();
      $('cp_Didi').value='115';$('saveS').click();
      const afterInvalid=S.s.com.Didi;
      $('cp_Didi').value='20';$('cp_Uber').value='$5.000';$('saveS').click();
      return {afterInvalid,newRate:S.s.com.Didi,legacy:S.d[0].com,fixed:S.d.slice(1).map(x=>x.com),total:calc().com};
    }""")
    assert result == {"afterInvalid": 15, "newRate": 20, "legacy": 15000, "fixed": [3000,0], "total":18000}, result
    print("PASS invalid 115% rejected; legacy percentage and one fixed fee per app/day preserved")

    result = page.evaluate("""() => ({
      single:calculateShifts([['22:00','02:00']]),
      next:calculateShifts([['22:00','02:00'],['02:30','04:00']]),
      overlap:calculateShifts([['22:00','02:00'],['01:30','04:00']]),
      dayOverlap:calculateShifts([['06:00','08:30'],['08:15','09:00']]),
      twentyFour:calculateShifts([['07:00','19:00'],['19:00','07:00']])
    })""")
    assert result == {"single":{"minutes":240,"overnight":True},"next":{"minutes":330,"overnight":True},"overlap":None,"dayOverlap":None,"twentyFour":{"minutes":1440,"overnight":True}},result
    page.evaluate("""() => {
      showTab("reg");window.MotoTabs?.select("reg","form");
      $('shift-mode').checked=true;$('shift-second').checked=false;
      $('shift-start-1').value='22:00';$('shift-end-1').value='02:00';refreshShifts();
    }""")
    assert "día siguiente" in page.locator("#shift-total").inner_text()
    print("PASS overnight recalculates and shows next day; overlapping shifts rejected")

    result = page.evaluate("""() => {
      const f=iso(new Date()); S.d=[];S.x={[f]:{bon:30000,prop:5000,otr:2000}};
      S.k={[f]:{km:40,h:3}};S.s.fijos=1200000;S.s.dias=24;S.s.fmode='calc';
      fix();renderJ();const worked=calc();
      const rows=buildMovementRows(f.slice(0,7));
      S.k={};const incentive=calc();
      return {worked:[worked.ing,worked.dias,Math.round(worked.fijos)],incentive:[incentive.dias,incentive.fijos],labels:rows.map(r=>r[3]),extras:rows.filter(r=>r[2]==="Ingreso adicional").map(r=>r[6]),fields:rows.at(0).length};
    }""")
    assert result == {"worked":[37000,1,57143],"incentive":[0,0],"labels":["",""],"extras":[37000],"fields":11},result
    print("PASS solo incentive does not count as work; bonus with work does; CSV preserves extra income without itemizing bonuses")

    result = page.evaluate("""() => {
      const f=iso(new Date()); S.d=[{id:5,f,app:'Didi',ing:100000,com:20000,day:1}];S.k={[f]:{km:100,h:4.5}};
      S.x={}; S.g=[{id:91,f,c:'Gasolina',v:30000}];
      S.s.galon=16500;S.s.kmgal=110;S.s.mant=130;S.s.gmode='calc';S.s.mmode='calc';S.s.fmode='real';
      showTab('res');renderRes();
      const o=calc();return [o.netoRegistrado,o.neta,$('kv').textContent,$('vehicle-provision').textContent];
    }""")
    assert result[:2] == [50000,52000] and "$52.000" in result[2], result
    assert page.locator("#finance-overview, #fnota").count() == 0
    print("PASS distinct ledgers keep their formulas; only the configured result stays in the folded cost detail")

    profit = page.evaluate("""() => {
      const f=iso(new Date());
      S.x={[f]:{bon:30000,prop:15000,otr:5000}};
      S.g=[{id:91,f,c:'Gasolina',v:105000}];
      S.b.e=[{id:92,f,c:'Compras',v:7000}];
      S.s.gmode=S.s.mmode=S.s.fmode='real';
      renderRes();
      const amounts=()=>[...$('finance-rates').querySelectorAll('.num')].map(x=>[x.textContent,x.classList.contains('neg'),x.classList.contains('pos')]);
      const withBoth=amounts();
      S.k[f].h=0; renderRes();
      const result={withBoth,withoutHours:amounts(),net:calc().neta,text:$('kv').textContent};
      S.k[f].h=4.5;
      return result;
    }""")
    assert profit["net"] == 25000, profit
    assert profit["withBoth"] == [["-$200",True,False],["-$4.444",True,False]], profit
    assert profit["withoutHours"] == [["-$200",True,False],["—",False,False]], profit
    assert "Utilidad de la moto según ajustes" in profit["text"]
    assert "sin bonos" in page.locator("#finance-rates-title + p").inner_text()
    assert page.locator("#finance-rates .num.neg").evaluate(
        "(amount) => {const swatch=document.createElement('span');swatch.className='neg';amount.after(swatch);"
        "const isLossColor=getComputedStyle(swatch).color===getComputedStyle(amount).color;swatch.remove();return isLossColor;}"
    )
    for width in (320,375,402):
        page.set_viewport_size({"width":width,"height":874})
        assert page.locator("#t-res").evaluate("(el)=>el.scrollWidth<=el.clientWidth+1"), width
    page.get_by_text("Tendencias diarias",exact=True).click()
    page.locator("#ievo .daily-row").first.wait_for()
    assert page.locator("#ievo .daily-row").count() in (7,14)
    print("PASS negative bonus/propina-excluded rates use the shown sign even when net is positive; missing hours not green")

    page.locator("#settings-menu > summary").click()
    page.locator(".d-row[data-settings-route=respaldo]").click()
    page.evaluate("""() => {const b=$("csv");const d=b.closest("details");if(d)d.open=true;}""")
    with page.expect_download() as downloading:
        page.locator("#csv").click()
    download = downloading.value
    assert download.suggested_filename == "movimientos-mi-moto.csv", download.suggested_filename
    with download.path().open(encoding="utf-8-sig", newline="") as f:
        movements=list(csv.DictReader(f))
    income=next(row for row in movements if row["Tipo"]=="Ingreso")
    assert income["Comisión COP"]=="20000"
    assert any(row["Horas"]=="4.5" and row["Km"]=="100" for row in movements)
    assert not errors, errors
    print("PASS browser CSV download includes fee and fractional distance/time fields")
    browser.close()
