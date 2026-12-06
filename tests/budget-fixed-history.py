"""Synthetic browser checks for fixed payment classification and budget priorities."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
public = root / "public"
host = "budget-fixed-history.test"
exe = root.parent / "moto-preview" / "chromium"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM", str(exe) if exe.exists() else None))
    page = browser.new_page(viewport={"width": 320, "height": 874}, is_mobile=True, timezone_id="America/Bogota")
    page.clock.set_fixed_time(datetime(2026, 12, 5, 16, tzinfo=timezone.utc))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def route(request):
        url = urlsplit(request.request.url)
        path = public / (url.path.removeprefix("/") or "index.html")
        if url.netloc != host:
            return request.abort()
        return request.fulfill(path=path) if path.parent == public and path.exists() else request.fulfill(status=404, body="")

    page.route("**/*", route)
    page.goto("http://" + host, wait_until="domcontentloaded")
    page.evaluate("""() => {
      S.b.cat={Arriendo:100000,Saldo:30000,Mercado:50000,Eventos:20000,Marca:18000,Cuota:10000};
      S.b.payDays={Arriendo:3,Saldo:25,Marca:4}; S.b.cycles={Cuota:{start:'2026-12-02',days:7}};
      S.b.e=[
        {id:1,f:'2026-12-04',c:'Arriendo',v:7000,budgetFixed:true},
        {id:2,f:'2026-12-02',c:'Arriendo',v:10000},
        {id:3,f:'2026-12-02',c:'Mercado',v:25000},
        {id:4,f:'2026-12-03',c:'Eventos',v:25000},
        {id:5,f:'2026-12-04',c:'Saldo',v:22000},
        {id:6,f:'2026-12-04',c:'Cuota',v:10000},
      ];
      S.b.paidOutside=[{name:'Marca',month:'2026-12',amount:18000}];
      S.b.occurrenceMarks=[{kind:'cycle',name:'Cuota',date:'2026-12-02',expenseId:6,paidAt:'2026-12-04',amount:10000}];
      $('bm').value='2026-12'; all();
    }""")
    paid = page.locator(".paid-payments")
    expect(paid.locator(":scope > summary")).to_contain_text("$67.000")
    expect(paid.get_by_text("Cuota", exact=True)).to_have_count(1)
    expect(paid.get_by_text("Fecha programada · Vie 04/12")).to_have_count(1)
    assert page.locator('#bbars section[aria-label="Fijos"] .budget-progress').first.inner_text().startswith("Arriendo")
    assert page.locator('#bbars section[aria-label="Flexibles"] .budget-progress').first.inner_text().startswith("Eventos")
    expect(page.locator("#bbars")).to_contain_text("Pago vencido")
    page.evaluate("""() => {
      buildBud();
      for(const [name,value] of [['Arriendo',''],['Mercado','15'],['Marca',''],['Cuota','']]) {
        $('bd_'+BK.indexOf(name)).value=value;
      }
      if(!applyBud()) throw new Error('No se guardó el cambio de tipo');
      all();
    }""")
    expect(paid.locator(":scope > summary")).to_contain_text("$67.000")
    expect(paid.get_by_text("Mercado", exact=True)).to_have_count(0)
    expect(paid.get_by_text("Arriendo", exact=True)).to_have_count(2)
    expect(paid.get_by_text("Cuota", exact=True)).to_have_count(1)
    expect(paid.get_by_text("Fecha programada · Vie 04/12")).to_have_count(1)
    assert page.evaluate("S.b.e.find(e=>e.id===2).budgetFixed") is True
    assert page.evaluate("S.b.e.find(e=>e.id===3).budgetFixed") is False
    assert page.evaluate("S.b.paidOutside[0].paidAt") is None
    expect(page.locator('#bbars section[aria-label="Fijos"]')).to_contain_text("Mercado")
    expect(page.locator('#bbars section[aria-label="Flexibles"]')).to_contain_text("Arriendo")
    page.evaluate("openExpense('personal',S.b.e.find(e=>e.id===2))")
    page.locator("#gf").fill("2026-12-03")
    page.locator("#gv").fill("11.000")
    page.locator("#addG").click()
    assert page.evaluate("S.b.e.find(e=>e.id===2).budgetFixed") is True
    expect(paid.locator(":scope > summary")).to_contain_text("$68.000")
    page.evaluate("openExpense('personal')")
    page.locator("#gc").select_option("Mercado")
    page.locator("#gv").fill("2.000")
    page.locator("#addG").click()
    assert page.evaluate("S.b.e.find(e=>e.c==='Mercado'&&e.v===2000).budgetFixed") is True
    expect(paid.locator(":scope > summary")).to_contain_text("$70.000")
    assert not errors, errors
    browser.close()
    print("OK: avance por tipo, prioridad de vencidos/excedidos, clasificación histórica, fecha programada y pagos vinculados sin duplicados")
