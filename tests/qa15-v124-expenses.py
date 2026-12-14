"""Mi Moto: audit F05–F10 and F12 via mobile WebKit with synthetic local data."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

assets=Path(__file__).resolve().parents[1]/"public"
host="moto-121-audit-forms.test"
def route(r):
    u=urlsplit(r.request.url)
    f=assets/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not f.is_file() or not f.is_relative_to(assets): return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)
with sync_playwright() as w:
 b=w.webkit.launch()
 for width,theme in ((320,"dark"),(402,"dark"),(430,"light")):
  p=b.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
  p.set_default_timeout(7000)
  p.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
  p.clock.set_fixed_time(datetime(2026,12,14,18,tzinfo=timezone.utc))
  p.route("**/*",route)
  p.goto("https://"+host,timeout=60000)
  L=p.locator
  def tap_save_expense():
   # Bring the target to mid-screen, as a user would scroll past the global
   # Undo button. Actionability and the real WebKit touch remain mandatory.
   save_button=L("#addG")
   save_button.evaluate("(button) => button.scrollIntoView({block:'center',behavior:'instant'})")
   save_button.tap()
  p.evaluate("""()=>{S.wallets=[{name:'Nequi',balance:100000},{name:'Efectivo',balance:100000}];
   S.b.cat={Comida:100000};S.b.e=[{id:5,f:'2026-12-13',c:'Comida',v:500,wallet:'efectivo',paymentState:'paid'}];
   S.gc=['Gasolina'];all();}""")
  p.evaluate("showTab('ini')")
  L("#quick-expense").tap()
  L("#gv").fill("22000")
  L("#expense-note").fill("Nuevo almuerzo")
  L("#expense-wallet").select_option("nequi")
  L("#gt").select_option("personal")
  expect(L("#expense-wallet")).to_have_value("nequi")
  tap_save_expense()
  assert p.evaluate("S.wallets.map(a=>a.balance)")==[78000,100000]
  p.evaluate("showTab('ini')")
  L("#quick-expense").tap()
  L("#dictate-expense").tap()
  L("#expense-dictation").fill("Pagué 20.000 de gasolina por Nequi el viernes")
  L("#parse-expense").tap()
  expect(L("#gf")).to_have_value("")
  expect(L("#dictation-result")).to_contain_text("elige la fecha")
  assert p.evaluate("parseExpenseAmount($('gv').value)")==20000
  tap_save_expense()
  assert p.evaluate("S.g.length")==0
  L("#gf").fill("2026-12-11")
  tap_save_expense()
  assert p.evaluate("S.g[0].f")=="2026-12-11"
  p.evaluate("showTab('ini')")
  L("#quick-expense").tap()
  p.evaluate("""()=>{
   $('expense-search').value='zz inexistente';
   $('expense-search').dispatchEvent(new Event('input'));
  }""")
  L("#gv").fill("32000")
  L("#expense-note").fill("Nuevo gasto")
  tap_save_expense()
  expect(L("#expense-search")).to_have_value("")
  expect(L("#hist")).to_contain_text("Nuevo gasto")
  assert p.evaluate("""[expenseDictationDate('pague 20.000 ayer').value,expenseDictationDate('pague 20.000 hoy').value,expenseDictationDate('pague 20.000 el 11/12/2026').value,expenseDictationDate('pagué 20.000 el miércoles').value]""")==["2026-12-13","2026-12-14","",""]
  L("#expense-wallet").select_option("")
  L("#gt").select_option("personal")
  expect(L("#expense-wallet")).to_have_value("")
  p.close()
  print(width,theme,"PASS")
