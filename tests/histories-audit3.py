"""Exercise maintenance history and the unified expense table with dummy data."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
host = "moto-history-audit.test"
with sync_playwright() as w:
    browser = w.webkit.launch() if os.getenv("MOTO_ENGINE")=="webkit" else w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = browser.new_page(viewport={"width":320,"height":844}, is_mobile=True, has_touch=True,
                         timezone_id="America/Bogota", color_scheme="dark")
    p.set_default_timeout(5000)
    p.clock.set_fixed_time(datetime(2026, 12, 6, 16, tzinfo=timezone.utc))
    def route(req):
        u = urlsplit(req.request.url)
        f = root / (u.path[1:] or "index.html")
        return req.fulfill(path=f) if u.netloc == host and f.parent == root and f.is_file() else req.abort()
    p.route("**/*", route)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("http://" + host)
    p.evaluate("""()=>{
      S.b.cat={Arriendo:80000};S.b.payDays={};S.b.cycles={};
      S.b.e=Array.from({length:16},(_,i)=>({
        id:i+1,c:'Arriendo',f:i===0?'2026-11-25':'2026-12-01',...(i===0?{budgetMonth:'2026-12'}:{}),v:(i+1)*1000,n:'Movimiento '+(i+1)
      }));
      S.b.e.push({id:21,c:'Arriendo',f:'2026-11-26',v:9000,n:'Mes de noviembre'});
      S.m=Array.from({length:16},(_,i)=>({
        id:100+i,c:'Aceite y filtro',f:'2026-12-01',km:31000+i,
        v:25000,int:2000,n:'Mantenimiento '+(i+1)
      }));
      all();
    }""")
    expected_pages = ["Mostrando 1–5 de 16", "Mostrando 6–10 de 16",
                      "Mostrando 11–15 de 16", "Mostrando 16 de 16"]
    p.locator('nav [data-t=bud]').click()
    expect(p.get_by_text("Movimientos del presupuesto", exact=True)).to_have_count(0)
    p.locator("#budget-expense-history").click()
    expect(p.locator("#expense-month-basis")).to_have_value("budget")
    expect(p.locator("#expense-budget-page-prev")).to_be_disabled()
    expect(p.locator("#expense-budget-count")).to_have_text("Mostrando 1–15 de 16")
    ids = p.locator('#hist button[data-a=e]').evaluate_all("(xs)=>xs.map(x=>Number(x.dataset.id))")
    assert ids == list(range(16,1,-1))
    p.locator("#expense-budget-page-next").click()
    expect(p.locator("#expense-budget-page-next")).to_be_disabled()
    expect(p.locator("#expense-budget-count")).to_have_text("Mostrando 16 de 16")
    expect(p.locator("#hist time")).to_have_attribute("datetime","2026-11-25")
    expect(p.locator("#hist")).to_contain_text("Presupuesto:")
    p.locator("#hist summary").click()
    p.locator("#row-action-sheet").get_by_role("button",name="Editar gasto").press("Enter")
    expect(p.locator("#expense-note")).to_have_value("Movimiento 1")
    p.locator("#expense-note").fill("Movimiento 1 editado")
    p.locator("#addG").click()
    p.locator('#t-gas [data-work-switch=history]').click()
    expect(p.locator("#gfm")).to_have_value("2026-12")
    expect(p.locator("#hist")).to_contain_text("Movimiento 1 editado")
    assert p.evaluate("S.b.e.find(e=>e.id===1).budgetMonth")== "2026-12"
    p.locator("#expense-month-basis").select_option("date")
    expect(p.locator("#hist")).not_to_contain_text("Movimiento 1 editado")
    p.locator("#gfm").fill("2026-11")
    expect(p.locator("#hist")).to_contain_text("Movimiento 1 editado")
    expect(p.locator("#hist")).to_contain_text("Mes de noviembre")
    p.locator("#expense-month-basis").select_option("budget")
    expect(p.locator("#hist")).not_to_contain_text("Movimiento 1 editado")
    expect(p.locator("#hist")).to_contain_text("Mes de noviembre")
    p.locator("#gft").select_option("moto")
    expect(p.locator("#expense-budget-filter")).to_be_hidden()
    p.locator("#gft").select_option("personal")
    p.locator("#expense-clear-filters").click()
    expect(p.locator("#expense-month-basis")).to_have_value("date")
    assert p.locator("#expense-history").evaluate("(el)=>el.scrollWidth <= el.clientWidth + 1")
    p.locator('nav [data-t=res]').click()
    expect(p.locator("#finance-rates")).to_be_visible()
    expect(p.locator("#month-comparison")).to_be_visible()
    expect(p.locator("#kv")).to_be_hidden()
    expect(p.locator("#apps")).to_be_hidden()
    expect(p.locator("#finance-overview, #fnota")).to_have_count(0)
    assert p.locator("#t-res").evaluate("(el)=>el.scrollWidth <= el.clientWidth + 1")
    p.evaluate("S.vehicleObligations=[{id:'qa',date:'2027-01-03',name:'SOAT',amount:360000}]; S.s.dias=20;renderOb();")
    p.locator("#moto-trigger").click()
    expect(p.locator("#moto-summary-reserve")).to_contain_text("$30.000")
    p.locator("#moto-view-summary .moto-cta [data-moto-action=obligations]").click()
    expect(p.locator("#vehicle-provision")).to_contain_text("$1.500")
    p.locator("#moto-view-back").click()
    p.locator("[data-moto-route=maintenance]").click()
    p.get_by_text("Historial de mantenimiento", exact=True).click()
    ids = []
    for n,label in enumerate(expected_pages):
        expect(p.locator("#maintenance-count")).to_have_text(label)
        ids += [int(value) for value in p.locator("#mhist button").evaluate_all("(xs)=>xs.map(x=>x.dataset.id)")]
        if n < 3:
            p.locator("#maintenance-next").click()
    assert ids == list(range(115,99,-1))
    expect(p.locator("#maintenance-next")).to_be_disabled()
    expect(p.locator("#mhist")).to_contain_text("Mantenimiento 1")
    # Real delete of a synthetic, unlinked maintenance after confirmation.
    p.locator("#mhist button").click()
    p.locator("#mhist button").click()
    expect(p.locator("#maintenance-count")).to_have_text("Mostrando 11–15 de 15")
    assert p.locator("#maintenance-prev").evaluate("(b)=>b.getBoundingClientRect().height") >= 44
    assert p.locator("#maintenance-next").evaluate("(b)=>b.getBoundingClientRect().height") >= 44
    assert p.locator("#moto-panel").evaluate("(el)=>el.scrollWidth <= el.clientWidth + 1")
    p.locator("#moto-close").click()
    p.locator("#moto-trigger").click()
    p.locator("[data-moto-route=maintenance]").click()
    expect(p.locator("#maintenance-count")).to_have_text("Mostrando 11–15 de 15")
    assert not errors, errors
    print("PASS: expense filter by date vs. budget month, cross-month edit, maintenance pagination, finance simplification, and reserve in Mi moto at 320px.")
