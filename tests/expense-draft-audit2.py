"""Protect the expense form from replacing a draft; use only synthetic local data."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
host = "moto-audit-expense-draft.test"
with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = browser.new_page(viewport={"width":320, "height":820}, is_mobile=True, has_touch=True,
                         timezone_id="America/Bogota")
    p.clock.set_fixed_time(datetime(2026, 12, 6, 16, tzinfo=timezone.utc))
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))

    def route(r):
        u = urlsplit(r.request.url)
        file = root / (u.path[1:] or "index.html")
        return r.fulfill(path=file) if u.netloc == host and file.parent == root and file.is_file() else r.abort()

    p.route("**/*", route)
    p.goto("http://" + host)
    p.evaluate("""() => {
        S.g=[{id:202,f:'2026-12-05',c:'Gasolina',v:6400,d:'Tanqueada anterior'}];
        S.b.cat={'Compras':150000,'Parqueadero':100000};
        S.b.e=[{id:303,f:'2026-12-03',c:'Compras',v:47000,n:'Personal anterior'}];
        S.wallets=[{name:'Nequi',balance:200000},{name:'Efectivo',balance:90000}]; all();
    }""")

    def nav(target):
        p.locator("nav [data-t=" + target + "]").click()

    prompt = p.locator("#expense-draft-prompt")
    keep = p.get_by_role("button", name="Seguir editando", exact=True)
    discard = p.get_by_role("button", name="Descartar gasto", exact=True)
    def snapshot():
        return p.evaluate("expenseFormSnapshot()")

    p.locator("#quick-expense").click()
    expect(prompt).to_be_hidden()
    p.locator("#gt").select_option("personal")
    p.locator("#gf").fill("2026-12-02")
    p.locator("#expense-budget-next").check()
    p.locator("#gc").select_option("Parqueadero")
    p.locator("#expense-wallet").select_option("nequi")
    p.locator("#gv").fill("25000")
    p.locator("#expense-note").fill("Conservar todos los campos")
    entered = snapshot()

    nav("ini")
    nav("gas")  # ordinary navigation does not replace the contents
    expect(prompt).to_be_hidden()
    assert snapshot() == entered
    nav("ini")
    p.locator("#quick-expense").click()
    expect(prompt).to_be_visible()
    expect(keep).to_be_focused()
    for width in (320, 390, 430):
        p.set_viewport_size({"width":width,"height":820})
        assert prompt.evaluate("(e)=>e.scrollWidth <= e.clientWidth + 1"), width
        assert all(b.bounding_box()["height"] >= 44 for b in (keep, discard)), width
    keep.click()
    expect(prompt).to_be_hidden()
    assert snapshot() == entered

    nav("bud")
    p.locator("#personal-expense").click()
    expect(prompt).to_be_visible()
    keep.click()
    assert snapshot() == entered

    p.locator("#t-gas [data-work-switch=history]").click()
    expect(p.locator("#gv")).to_be_hidden()
    table = p.get_by_role("table", name="Movimientos de gastos", exact=True)
    table.locator("summary").click()
    p.locator("#row-action-sheet").get_by_role("button",name="Editar gasto").click()
    expect(prompt).to_be_visible()
    keep.click()
    assert snapshot() == entered
    p.locator("#t-gas [data-work-switch=history]").click()
    menu = table.locator("summary")
    if menu.get_attribute("aria-expanded") != "true" and not menu.evaluate("(e)=>e.parentElement.open"):
        menu.click()
    p.locator("#row-action-sheet").get_by_role("button",name="Editar gasto").click()
    discard.click()
    expect(p.locator("#expense-note")).to_have_value("Personal anterior")
    expect(p.locator("#gf")).to_have_value("2026-12-03")
    expect(p.locator("#gv")).to_have_value("$47.000")

    p.locator("#expense-note").fill("Edición pendiente")
    p.locator("#cancel-expense").click()
    expect(prompt).to_contain_text("Si cancelas la edición")
    keep.click()
    expect(p.locator("#expense-note")).to_have_value("Edición pendiente")
    p.locator("#cancel-expense").click()
    discard.click()
    expect(p.locator("#expense-note")).to_have_value("")
    expect(p.locator("#gv")).to_have_value("")
    expect(prompt).to_be_hidden()

    p.evaluate("openRunningCostExpense(17500)")
    expect(p.locator("#expense-note")).not_to_have_value("")
    estimate = snapshot()
    nav("ini")
    p.locator("#quick-expense").click()
    expect(prompt).to_be_visible()
    keep.click()
    assert snapshot() == estimate
    nav("ini")
    p.locator("#quick-expense").click()
    discard.click()
    expect(p.locator("#gt")).to_have_value("moto")
    expect(p.locator("#gv")).to_have_value("")
    expect(prompt).to_be_hidden()
    assert p.evaluate("S.g.length===1 && S.b.e.length===1")
    assert not errors, errors
    print("PASS: draft protection across tabs, Inicio, Presupuesto, history, cancel and running cost")
