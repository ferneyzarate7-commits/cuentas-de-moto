"""Audit 15: confirmed balances survive failed writes, accessible calendar and balanced rows."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="wallet-calendar-audit15.test"

def route(r):
    u=urlsplit(r.request.url)
    f=root/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not f.is_file() or f.parent!=root:
        return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)

with sync_playwright() as w:
    b=w.webkit.launch() if not os.getenv("CHROMIUM_ONLY") else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    p=b.new_page(viewport={"width":320,"height":844},is_mobile=True,has_touch=True,color_scheme="dark",timezone_id="America/Bogota")
    p.clock.set_fixed_time(datetime(2026,12,9,16,tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
    p.route("**/*",route)
    p.goto("https://"+host)
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.evaluate("""()=>{
      S.wallets=[{name:'Nequi',balance:100000},{name:'Efectivo',balance:0},{name:'BBVA',balance:0},{name:'Billetera auxiliar con un nombre muy largo',balance:0}];
      S.openingBalances={'2026-12':100000};
      all();save({requireLocal:true});resetUndoBaseline();
      window.base=()=>JSON.parse(localStorage.getItem(cacheKey)).data;
      window.put=Storage.prototype.setItem;
      window.fail=()=>{Storage.prototype.setItem=function(k,v){if(k===cacheKey)throw new DOMException('Synthetic quota','QuotaExceededError');return put.call(this,k,v);};};
      window.recover=()=>{Storage.prototype.setItem=put;};
    }""")
    p.locator("#wallet-toggle").tap()
    row=p.locator(".wallet-account").evaluate_all("""es=>es.map(e=>{
      const {x,y,width}=e.getBoundingClientRect(), label=e.querySelector(".wallet-name-button"),amount=e.querySelector(".wallet-inline-amount");
      return {x,y,w:width,label:label.getBoundingClientRect().height,clamp:getComputedStyle(label).webkitLineClamp,amount:amount.getBoundingClientRect().y}
    })""")
    assert len(row)==4 and row[3]["y"]>row[0]["y"],row
    assert abs(row[3]["x"]-row[1]["x"])<1,row
    assert max(v["amount"] for v in row[:3])-min(v["amount"] for v in row[:3])<1,row
    assert row[3]["label"]>=44 and row[3]["clamp"]=="2",row
    longname="Billetera auxiliar con un nombre muy largo"
    p.get_by_role("button",name=longname,exact=True).tap()
    expect(p.locator("#wallet-name-reveal strong")).to_have_text(longname)
    field=p.locator("#wallet-balance-0")
    warning=p.locator("#wallet-recovery-message")
    retry=p.locator("#wallet-retry")
    p.evaluate("fail()")
    field.fill("150000")
    field.press("Enter")
    expect(field).to_have_value("$100.000")
    expect(warning).to_contain_text("No se guardó $150.000")
    assert p.evaluate("[walletAccounts()[0].balance,base().wallets[0].balance]")==[100000,100000]
    p.evaluate("recover()")
    retry.tap()
    expect(field).to_have_value("$150.000")
    assert p.evaluate("base().wallets[0].balance")==150000

    p.locator("#wallet-editor > summary").tap()
    p.locator("#wallet-source").select_option("Didi")
    amount=p.locator("#wallet-amount")
    amount.fill("17000")
    p.evaluate("fail()")
    p.get_by_role("button",name="Guardar saldo",exact=True).tap()
    expect(warning).to_contain_text("No se guardó el saldo")
    expect(amount).to_have_value("17000")
    assert p.evaluate("walletAccounts().length")==4
    p.evaluate("recover()")
    retry.tap()
    expect(p.get_by_role("textbox",name="Saldo de Didi",exact=True)).to_have_value("$17.000")
    assert p.evaluate("base().wallets.length")==5
    row5=p.locator(".wallet-account").evaluate_all("es=>es.map(e=>e.getBoundingClientRect().toJSON())")
    assert abs((row5[3]["left"]+row5[4]["right"])-(row5[0]["left"]+row5[2]["right"]))<1
    p.evaluate("fail()");p.once("dialog",lambda d:d.accept())
    remove=p.get_by_role("button",name="Eliminar saldo de Didi",exact=True)
    expect(remove).to_be_hidden()
    p.locator("#wallet-manage > summary").tap()
    remove.tap()
    expect(warning).to_contain_text("No se eliminó")
    assert p.evaluate("base().wallets.length")==5
    p.evaluate("recover()");p.once("dialog",lambda d:d.accept());retry.tap()
    expect(p.get_by_role("textbox",name="Saldo de Didi",exact=True)).to_have_count(0)
    assert p.evaluate("base().wallets.length")==4

    p.locator("#opening-editor > summary").tap()
    p.locator("#opening-amount").fill("25.50")
    p.locator("#opening-form button").first.tap()
    expect(warning).to_contain_text("Escribe un saldo en pesos enteros")
    expect(p.locator("#opening-amount")).to_have_value("25.50")
    assert p.evaluate("base().openingBalances['2026-12']")==100000
    p.evaluate("fail()")
    p.locator("#opening-amount").fill("195000")
    p.locator("#opening-form button").first.tap()
    expect(warning).to_contain_text("No se guardó el saldo inicial")
    assert p.evaluate("[S.openingBalances['2026-12'],base().openingBalances['2026-12']]")==[100000,100000]
    expect(p.locator("#opening-amount")).to_have_value("$195.000")
    p.evaluate("recover()");retry.tap()
    assert p.evaluate("base().openingBalances['2026-12']")==195000
    p.evaluate("fail()")
    p.locator("#opening-auto").tap()
    expect(warning).to_contain_text("Se conserva el saldo inicial")
    assert p.evaluate("base().openingBalances['2026-12']")==195000
    p.evaluate("recover()");retry.tap()
    assert p.evaluate("!Object.hasOwn(base().openingBalances,'2026-12')")
    p.keyboard.press("Escape")
    p.locator("#home-fixed-progress > summary").tap()
    p.locator("#fixed-calendar > summary").tap()
    holiday=p.get_by_role("list",name="Festivos del mes").get_by_role("button",name="08/12 · Inmaculada Concepción")
    expect(holiday).to_be_visible()
    assert holiday.evaluate("e=>e.getBoundingClientRect().height")>=44
    holiday.tap()
    expect(p.locator("#fixed-calendar-detail")).to_contain_text("Inmaculada Concepción")
    expect(p.locator('td[data-day="2026-12-08"] button')).to_have_attribute("aria-pressed","true")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    b.close()
    print("PASS inline/create/delete/opening/recalculate after quota, three columns with centered partial row, and 44px festive controls.")
