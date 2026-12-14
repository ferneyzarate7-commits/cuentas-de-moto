"""Preserve user's explicitly excluded 2000→2200 odometer correction."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]/"public"
host="audit-v122-odometer.test"

def route(r):
    u=urlsplit(r.request.url)
    asset=root/(u.path.lstrip("/") or "index.html")
    if u.hostname!=host or asset.parent!=root or not asset.is_file():return r.abort()
    if asset.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    return r.fulfill(path=asset)

with sync_playwright() as p:
    browser=p.webkit.launch()
    page=browser.new_page(viewport={"width":402,"height":844},is_mobile=True,has_touch=True,color_scheme="dark",timezone_id="America/Bogota")
    page.route("**/*",route)
    page.clock.set_fixed_time(datetime(2026,12,14,17,tzinfo=timezone.utc))
    page.goto("https://"+host)
    page.evaluate("""()=>{
      S.mo={marca:"Demo",km:2000};S.odo={value:2000,date:"2026-12-14",km:0};
      S.m=[{id:101,c:"Aceite de motor",f:"2026-12-09",km:2000,v:25000,int:2000,mes:0}];
      all();save({requireLocal:true});
    }""")
    before=page.evaluate("nextM()[0]")
    assert before["left"]==2000 and before["next"]==4000
    page.locator("#odometer-edit").tap()
    page.locator("#mk").fill("2200")
    page.locator("#mfs").tap()
    after=page.evaluate("nextM()[0]")
    assert page.evaluate("odometerValue()")==2200
    assert after["left"]==1800 and after["next"]==4000 and after["lastKm"]==2000
    print("PASS: corregir de 2.000 a 2.200 adelanta 200 km; historial del servicio se conserva.")
