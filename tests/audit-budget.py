"""Synthetic browser regression test. Run python tests/audit-budget.py from the repo."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
public = root / "public"
exe = root.parent / "moto-preview" / "chromium"
origin = "http://audit-budget.local"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=str(exe) if exe.exists() else None, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True, timezone_id="America/Bogota")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def route(request):
        url = request.request.url
        if not url.startswith(origin + "/"):
            return request.abort()
        name = urlparse(url).path[1:] or "index.html"
        path = public / name
        if path.parent == public and path.exists():
            return request.fulfill(path=path)
        return request.fulfill(status=404, body="")

    page.route("**/*", route)
    page.goto(origin, wait_until="domcontentloaded")
    page.locator("#odometer-edit").wait_for(timeout=6000)
    page.locator("#odometer-edit").click()
    edit = page.locator("#mk")
    edit.fill("38.500")
    page.locator("#mfs").click()
    assert page.evaluate("odometerValue()") == 38500
    edit.fill("3.85")
    page.locator("#mfs").click()
    assert edit.get_attribute("aria-invalid") == "true"
    assert page.evaluate("odometerValue()") == 38500
    edit.fill("20.000")
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.locator("#mfs").click()
    assert page.evaluate("odometerValue()") == 38500

    page.locator("#moto-close").click()

    fixture = page.evaluate('''() => {
      const today=iso(new Date()), now=today.slice(0,7), future=nextPlanMonth(now), past=iso(new Date(new Date().getFullYear(),new Date().getMonth()-1,1)).slice(0,7);
      S.b={...S.b,cat:{"Alimentación":100000,"Transporte":50000,"Servicios":80000},
        e:[{id:1,c:"Alimentación",f:now+"-01",v:25000},{id:2,c:"Alimentación",f:past+"-01",v:30000},{id:3,c:"Transporte",f:future+"-01",v:12000}],
        monthlyCat:{[now]:{Alimentación:125000},[future]:{Servicios:90000}}, payDays:{}, cycles:{}, archivedCategories:{}};
      $("bm").value=now; buildBud();renderBud();showTab("bud");
      return {now,future,past};
    }''')
    page.locator("#budget-settings").click()
    category = page.locator("#bcat details").filter(has_text="Alimentación")
    category.locator("summary").click()
    page.once("dialog", lambda dialog: dialog.accept())
    category.get_by_role("button", name="Archivar desde el próximo mes").click()
    assert "$25.000 / $125.000" in page.locator("#bbars").inner_text()
    assert page.evaluate("f=>categoryPlan('Alimentación', f.future)", fixture) == 0
    assert page.evaluate("f=>categoryPlan('Alimentación', f.past)", fixture) == 100000
    assert page.evaluate("S.b.e.length") == 3

    page.locator("#budget-plan-next").click()
    assert "Ya ajustado" in page.locator("#budget-plan-proposal").inner_text()
    assert "Alimentación" not in page.locator("#budget-plan-proposal").inner_text()
    page.locator("#budget-plan-apply").click()
    assert page.locator("#bm").input_value() == fixture["future"]
    assert page.evaluate("f=>S.b.monthlyCat[f.future]", fixture) == {"Servicios": 90000, "Transporte": 50000}
    assert "fecha futura" in page.locator("#budget-future-note").inner_text()
    assert "$12.000" in page.locator("#budget-future-note").inner_text()
    assert "GASTADO\n$0" in page.locator("#budget-totals").inner_text()
    assert page.evaluate("S.b.e.length") == 3
    page.locator("#budget-plan-next").click()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#budget-plan-revert").click()
    assert page.evaluate("f=>S.b.monthlyCat[f.future]", fixture) == {"Servicios": 90000}

    page.evaluate('''(f) => {
      $("bm").value=f.now;buildBud();renderBud();
      const index=BK.indexOf("Alimentación");
      $("ba_"+index).value="$160.000";
      $("bv_"+index).value="base";
      if(!applyBud())throw Error("expected budget edit");
      if(categoryPlan("Alimentación",f.past)!==100000)throw Error("historical plan was rewritten");
      if(categoryPlan("Alimentación",f.now)!==160000)throw Error("current plan was not updated");
    }''', fixture)

    page.evaluate('''() => {
      S.mo={...S.mo,placa:"ZZZ92Z",licencia:"DEMO123LIC",motor:"DEMO123MOTOR",vin:"DEMO123CHASIS"};
      S.vehicleInsurance={SOAT:"Póliza n.° 957910"};
      showTab("mot");
    }''')
    page.locator("[data-moto-route=profile]").click()
    page.locator("#moto-profile-more").get_by_text("Actualizar con formulario",exact=True).click()
    page.locator("#vehicle-prompt").click()
    prompt = page.locator("#vehicle-prompt-text").input_value()
    for value in ("DEMO123LIC", "DEMO123MOTOR", "DEMO123CHASIS", "957910"):
        assert value not in prompt, value
    # Scrolling a textarea can obscure the optional checkbox on tiny viewports.
    page.evaluate('''() => {$("vehicle-include-identifiers").checked=true;$("vehicle-include-identifiers").dispatchEvent(new Event("change"));}''')
    prompt = page.locator("#vehicle-prompt-text").input_value()
    for value in ("DEMO123LIC", "DEMO123MOTOR", "DEMO123CHASIS", "957910"):
        assert value in prompt, value
    assert not errors, errors
    browser.close()

print("OK: odómetro, archivo de categorías, copia/reversión de presupuesto y privacidad")
