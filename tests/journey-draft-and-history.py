"""Exercise journey date guards, the shift toggle, and browsing/editing historic data."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os

from playwright.sync_api import expect, sync_playwright

public = Path(__file__).resolve().parents[1] / "public"
host = "moto-journey.test"


def route(request):
    url = urlsplit(request.request.url)
    if url.netloc != host:
        return request.abort()
    file = public / (url.path[1:] or "index.html")
    return request.fulfill(path=file) if file.parent == public and file.is_file() else request.fulfill(status=404)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    page = browser.new_page(viewport={"width": 320, "height": 840}, is_mobile=True, has_touch=True,
                            timezone_id="America/Bogota")
    page.clock.set_fixed_time(datetime(2026, 12, 5, 17, tzinfo=timezone.utc))
    page.route("**/*", route)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://{host}")
    page.evaluate("""() => {
      for (let i=1;i<=40;i++) {
        const f=new Date(Date.UTC(2026,11,5-i)).toISOString().slice(0,10);
        S.k[f]={km:50,h:4.5};
        S.d.push({id:i,f,app:"Didi",ing:1000,com:0,day:1});
      }
      buildDay();loadDay();all();
    }""")

    page.locator('nav [data-t="reg"]').click()
    field = page.locator("#f")
    hours = page.locator("#h")
    page.locator("#km").fill("30")
    hours.fill("4,5")
    page.locator("#i_Didi").fill("7300")
    page.locator('[data-bonus-kind="daily"]').click()
    page.locator("#bonus-amount").fill("200")
    page.locator("#bonus-done").click()
    page.once("dialog", lambda dialog: dialog.dismiss())
    field.fill("2026-12-03")
    expect(field).to_have_value("2026-12-05")
    expect(page.locator("#i_Didi")).to_have_value("$7.300")
    expect(page.locator('[data-bonus-app="Didi"]')).to_have_text("Bono diario · $200")
    expect(page.locator("#day-value")).to_have_text("$7.500")
    expect(page.locator("#shift-options")).to_be_hidden()
    page.locator("#shift-toggle").click()
    page.locator("#shift-mode").check()
    expect(hours).to_have_value("")
    page.locator("#shift-start-1").fill("05:00")
    page.locator("#shift-end-1").fill("11:00")
    page.locator("#shift-second").check()
    page.locator("#shift-start-2").fill("14:00")
    page.locator("#shift-end-2").fill("18:00")
    expect(hours).to_have_value("10")
    page.locator("#shift-end-2").fill("18:30")
    expect(hours).to_have_value("10,5")
    page.locator("#shift-mode").uncheck()
    expect(hours).to_have_value("4,5")
    hours.fill("6")
    page.locator("#shift-mode").check()
    expect(hours).to_have_value("10,5")
    page.locator("#shift-mode").uncheck()
    expect(hours).to_have_value("6")

    page.locator('#t-reg [data-work-switch="history"]').click()
    rows = page.locator("#histI tbody tr")
    expect(rows).to_have_count(31)
    expect(page.locator("#journey-history-page")).to_have_text("1–31 de 40")
    expect(page.locator("#histI .ruta-history-hero strong")).to_have_text("$40.000")
    page.locator("#journey-history-next").click()
    expect(rows).to_have_count(9)
    expect(page.locator("#journey-history-page")).to_have_text("32–40 de 40")
    expect(page.locator("#histI .ruta-history-hero strong")).to_have_text("$40.000")
    oldest = rows.last
    expect(oldest.locator("time")).to_have_attribute("datetime", "2026-10-26")
    oldest.locator("summary").click()
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.locator("#row-action-sheet").get_by_role("button", name="Editar jornada").click()
    expect(page.locator("#journey-history")).to_be_visible()
    oldest.locator("summary").click()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#row-action-sheet").get_by_role("button", name="Editar jornada").click()
    expect(page.locator("#journey-register")).to_be_visible()
    expect(field).to_have_value("2026-10-26")
    expect(page.locator("#journey-edit-date")).to_have_text("Editando jornada")
    expect(page.locator("#i_Didi")).to_have_value("$1.000")
    expect(hours).to_have_value("4,5")
    expect(page.locator("#shift-options")).to_be_hidden()

    page.locator("#km").fill("51")
    page.locator("#addD").click()
    expect(page.locator("#addD")).to_have_text("Actualizar jornada")
    assert page.evaluate("S.k['2026-10-26'].km") == 51
    field.fill("2026-12-04")
    expect(field).to_have_value("2026-12-04")
    page.locator('#t-reg [data-work-switch="history"]').click()
    page.locator("#journey-history-month").select_option("2026-10")
    expect(rows).to_have_count(6)
    expect(page.locator("#histI .ruta-history-hero strong")).to_have_text("$6.000")
    expect(page.locator("#histI .ruta-history-hero small")).to_contain_text("6 jornadas")
    expect(page.locator("#journey-history-pagination")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert not errors, errors
    browser.close()

print("Journey draft cancellation/discard, manual hours, history pagination, month totals and editing passed.")
