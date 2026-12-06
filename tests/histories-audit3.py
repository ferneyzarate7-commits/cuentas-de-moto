"""Exercise the full maintenance and monthly budget histories with dummy data."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1] / "public"
host = "moto-history-audit.test"
with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = browser.new_page(viewport={"width":320,"height":844}, is_mobile=True, has_touch=True,
                         timezone_id="America/Bogota")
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
        id:i+1,c:'Arriendo',f:'2026-12-01',v:(i+1)*1000,n:'Movimiento '+(i+1)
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
    p.get_by_text("Movimientos del presupuesto", exact=True).click()
    expect(p.locator("#budget-movements-prev")).to_be_disabled()
    ids = []
    for n,label in enumerate(expected_pages):
        expect(p.locator("#budget-movements-count")).to_have_text(label)
        ids += [int(value) for value in p.locator("#bhist button").evaluate_all("(xs)=>xs.map(x=>x.dataset.id)")]
        if n < 3:
            p.locator("#budget-movements-next").click()
    assert ids == list(range(16,0,-1))
    expect(p.locator("#budget-movements-next")).to_be_disabled()
    expect(p.locator("#bhist time")).to_have_text("MAR | 01 - 12 - 26")
    p.locator("#bhist button").click()
    expect(p.locator("#expense-note")).to_have_value("Movimiento 1")
    p.locator("#expense-note").fill("Movimiento 1 editado")
    p.locator("#addG").click()
    p.locator('nav [data-t=bud]').click()
    expect(p.locator("#bm")).to_have_value("2026-12")
    expect(p.locator("#budget-movements-count")).to_have_text(expected_pages[-1])
    expect(p.locator("#bhist")).to_contain_text("Movimiento 1 editado")
    p.locator("#bm").fill("2026-11")
    expect(p.locator("#budget-movements-count")).to_have_text("Mostrando 1 de 1")
    expect(p.locator("#budget-movements-next")).to_be_hidden()
    p.locator("#bm").fill("2026-12")
    expect(p.locator("#budget-movements-count")).to_have_text(expected_pages[-1])
    p.locator('nav [data-t=gas]').click()
    p.locator('#t-gas [data-work-switch=history]').click()
    personal = p.locator('#hist tr').filter(has_text="Movimiento 1 editado")
    personal.locator('summary').click()
    p.locator('#row-action-sheet').get_by_role('button',name='Borrar gasto').press('Enter')
    p.locator('#row-action-sheet').get_by_role('button',name='¿Seguro?').press('Enter')
    p.locator('nav [data-t=bud]').click()
    expect(p.locator("#bm")).to_have_value("2026-12")
    expect(p.locator("#budget-movements-count")).to_have_text("Mostrando 11–15 de 15")
    p.locator("#moto-trigger").click()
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
    expect(p.locator("#maintenance-count")).to_have_text("Mostrando 11–15 de 15")
    assert not errors, errors
    print("PASS: all 16 rows in both histories, page ordering, month and edit preservation, clamping after deletion, 320px layout.")
