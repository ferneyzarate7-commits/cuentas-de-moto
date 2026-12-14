"""The exact same semantic green around Mi Moto; identical net figures appear once."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]/"public"
host="mimoto-neto-124.test"
def route(r):
 u=urlsplit(r.request.url)
 f=root/(u.path.lstrip("/") or "index.html")
 if u.hostname!=host or f.parent!=root or not f.is_file():return r.abort()
 if f.name=="supabase.js":return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
 return r.fulfill(path=f)

with sync_playwright() as w:
 b=w.webkit.launch()
 for width,theme in [(320,"dark"),(402,"dark"),(430,"light")]:
  p=b.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
  p.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc))
  p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
  p.route("**/*",route)
  p.goto("https://"+host)
  expect(p.locator('meta[name=app-version]')).to_have_attribute('content','1.24')
  error=[]
  p.on("pageerror",lambda e:error.append(str(e)))
  p.evaluate("""()=>{
   const f='2026-12-14';S.d=[{id:11,f,app:'Didi',ing:100000,com:6000,day:1}];
   S.k={[f]:{km:100,h:5}};S.x={};
   S.g=[{id:12,f,c:'Gasolina',v:15000},{id:13,f,c:'Mantenimiento',v:10000}];
   S.b.e=[];S.b.cat={Personal:1260000};S.b.monthlyCat={};
   S.s.gmode='real';S.s.mmode='real';S.s.fmode='real';
   S.s.galon=30000;S.s.kmgal=100;S.s.mant=200;S.openingBalances={'2026-12':100000};
   all();
  }""")
  before=p.evaluate("JSON.stringify([S.d,S.g,S.b,S.openingBalances,S.s])")
  net=p.locator(".net-tile .num"); detail=p.locator("#detail-body")
  expected="rgb(41, 189, 112)" if theme=="dark" else "rgb(0, 111, 61)"
  expect(net).to_have_text("$69.000")
  for sel in [".net-tile .num","#in",".fixed-calendar-count"]:
   expect(p.locator(sel).first).to_have_css("color",expected)
  p.locator(".net-basis-link").tap()
  expect(p.locator("#detail-title")).to_have_text("Cálculo del neto")
  expect(detail.get_by_text("$69.000",exact=True)).to_have_count(1)
  expect(detail).to_contain_text("Superaste la meta")
  expect(detail).to_contain_text("Neto + gasolina y mtto. pagados$94.000")
  expect(detail).to_contain_text("Meta para el verde$90.000")
  expect(detail).to_contain_text("coincide con el neto para presupuesto y la utilidad según ajustes")
  assert p.evaluate("JSON.stringify([S.d,S.g,S.b,S.openingBalances,S.s])")==before
  p.keyboard.press("Escape")
  p.evaluate("S.d[0].ing=95000;renderIni()")
  assert not net.evaluate("e=>e.classList.contains('pos')")
  p.evaluate("S.d[0].ing=96000;renderIni()")
  assert not net.evaluate("e=>e.classList.contains('pos')")
  p.locator(".net-basis-link").tap()
  expect(detail).to_contain_text("Igual a la meta$90.000")
  p.keyboard.press("Escape")
  p.evaluate("S.d[0].ing=97000;S.g[0].v=45000;S.g[1].v=18500;renderIni()")
  expect(net).to_have_text("$27.500")
  expect(net).to_have_class(__import__('re').compile(r"\bpos\b"))
  p.evaluate("S.g[0].v=0;S.g[1].v=0;renderIni()")
  expect(net).to_have_text("$91.000")
  expect(net).to_have_class(__import__('re').compile(r"\bpos\b"))
  p.evaluate("S.d[0].ing=100000;S.g[0].v=15000;S.g[1].v=10000;renderIni()")
  p.evaluate("S.s.gmode='calc';S.s.mmode='calc';renderIni()")
  p.locator(".net-basis-link").tap()
  expect(detail.get_by_text("$44.000",exact=True)).to_have_count(1)
  expect(detail).to_contain_text("Presupuesto y utilidad")
  then=p.evaluate("JSON.stringify([S.d,S.g,S.b,S.openingBalances,S.s])")
  p.keyboard.press("Escape")
  p.locator(".net-basis-link").tap()
  assert p.evaluate("JSON.stringify([S.d,S.g,S.b,S.openingBalances,S.s])")==then
  p.keyboard.press("Escape")
  p.evaluate("S.g.push({id:14,f:'2026-12-14',c:'Lavado',v:9000});renderIni()")
  p.locator(".net-basis-link").tap()
  for value in ("$60.000","$44.000","$35.000"):
   expect(detail.get_by_text(value,exact=True)).to_have_count(1)
  p.keyboard.press("Escape")
  p.evaluate("S.g[2].v=69000;renderIni()")
  expect(net).to_have_text("$0")
  assert not net.evaluate("e=>e.classList.contains('pos')||e.classList.contains('neg')")
  p.evaluate("S.g[2].v=80000;renderIni()")
  expect(net).to_have_text("-$11.000")
  assert net.evaluate("e=>e.classList.contains('neg')&&!e.classList.contains('pos')")
  assert not error,error
  print(width,theme,"PASS: green matches; today threshold, equality and expense add-back; records unchanged",flush=True)
  p.close()
 b.close()
