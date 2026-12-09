"""Standalone WebKit regression: sync redraw and midnight expense forms."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
host = "qa-resume.test"


def serve(route):
    request = urlsplit(route.request.url)
    file = root / (request.path.lstrip("/") or "index.html")
    if request.hostname != host or file.parent != root or not file.is_file():
        return route.abort()
    if file.name == "supabase.js":
        return route.fulfill(content_type="application/javascript",
                             body="window.MotoCloud={currentUser:async()=>null};")
    return route.fulfill(path=file)


with sync_playwright() as playwright:
    browser = playwright.webkit.launch()
    for width in (320, 402):
        p = browser.new_page(viewport={"width": width, "height": 870}, is_mobile=True,
                             has_touch=True, timezone_id="America/Bogota", color_scheme="dark")
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.route("**/*", serve)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        # Bogotá Dec 31, 23:59.
        p.clock.set_fixed_time(datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc))
        p.goto("https://" + host)
        p.locator("nav [data-t=reg]").tap()
        more = p.locator("#toggle-journey-apps")
        uber = p.locator("#i_Uber")
        expect(more).to_have_attribute("aria-expanded", "false")
        more.tap()
        uber.fill("12345")
        expect(uber).to_be_focused()
        # A new app from another session forces buildDay to rebuild the inputs.
        p.evaluate("""() => {
          const data=JSON.parse(JSON.stringify(S));
          data.ax=[...(data.ax||[]),'Aplicación de prueba'];
          displayData(data,{preserveJourney:true});
        }""")
        expect(more).to_have_attribute("aria-expanded", "true")
        expect(uber).to_be_visible()
        assert uber.evaluate("node => positivePesos(node.value)") == 12345
        expect(uber).to_be_focused()
        expect(p.locator("#day-value")).to_have_text("$12.345")
        # A second rebuild must not reopen a panel the user deliberately closed.
        more.tap()
        expect(uber).to_be_hidden()
        p.evaluate("""() => {
          const data=JSON.parse(JSON.stringify(S));
          data.ax=[...(data.ax||[]),'Otra prueba'];
          displayData(data,{preserveJourney:true});
        }""")
        expect(uber).to_be_hidden()
        expect(more).to_have_attribute("aria-expanded", "false")
        assert uber.evaluate("node => positivePesos(node.value)") == 12345

        # Clean form: a newly-synced stored amount in a secondary app should be revealed.
        p.evaluate("""() => {
          loadDay();
          const data=JSON.parse(JSON.stringify(S));
          data.d.push({id:707,f:'2026-12-31',app:'Uber',ing:21000,com:0,day:1});
          displayData(data,{preserveJourney:true});
        }""")
        expect(more).to_have_attribute("aria-expanded", "true")
        expect(uber).to_have_value("$21.000")
        assert not p.evaluate("journeyFormSnapshot()!==journeyFormBaseline")

        p.locator("nav [data-t=gas]").tap()
        gf = p.locator("#gf")
        expect(gf).to_have_value("2026-12-31")
        p.evaluate("window.auditExpenseSnapshot=JSON.stringify(S)")
        p.clock.set_fixed_time(datetime(2027, 1, 1, 5, 1, tzinfo=timezone.utc))
        p.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));")
        expect(gf).to_have_value("2027-01-01")
        expect(p.locator("#gf-weekday")).to_contain_text("01")
        assert p.evaluate("JSON.stringify(S)===window.auditExpenseSnapshot && !expenseFormHasDraft()")

        p.locator("#expense-note").fill("No tocar borrador")
        p.clock.set_fixed_time(datetime(2027, 1, 2, 5, 1, tzinfo=timezone.utc))
        p.evaluate("window.dispatchEvent(new Event('pageshow'));")
        expect(gf).to_have_value("2027-01-01")
        expect(p.locator("#expense-note")).to_have_value("No tocar borrador")

        p.evaluate("clearExpenseForm('personal')")
        expect(gf).to_have_value("2027-01-02")
        p.locator("#expense-budget-next").check()
        p.clock.set_fixed_time(datetime(2027, 1, 3, 5, 1, tzinfo=timezone.utc))
        p.evaluate("window.dispatchEvent(new Event('pageshow'));")
        expect(gf).to_have_value("2027-01-02")
        expect(p.locator("#expense-budget-next")).to_be_checked()

        p.evaluate("clearExpenseForm('moto')")
        gf.fill("2027-01-01")
        gf.fill("2027-01-03")
        assert not p.evaluate("expenseFormHasDraft()"), "date is equal to baseline but was deliberately chosen"
        p.clock.set_fixed_time(datetime(2027, 1, 4, 5, 1, tzinfo=timezone.utc))
        p.evaluate("window.dispatchEvent(new Event('pageshow'));")
        expect(gf).to_have_value("2027-01-03")

        p.evaluate("""() => {
          S.g.push({id:543,c:'Gasolina',f:'2026-12-28',v:8000,d:'Editar sin cambiar fecha'});
          showExpenseRecord('moto',S.g.at(-1));
        }""")
        p.clock.set_fixed_time(datetime(2027, 1, 5, 5, 1, tzinfo=timezone.utc))
        p.evaluate("window.dispatchEvent(new Event('pageshow'));")
        expect(gf).to_have_value("2026-12-28")
        expect(p.locator("#gv")).to_have_value("$8.000")
        assert not errors, errors
        p.close()
    browser.close()
print("PASS 320/402 WebKit: disclosure/focus survive sync; midnight updates clean expenses only.")
