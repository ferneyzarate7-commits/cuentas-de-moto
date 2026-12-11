"""No duplicate app or category identifiers by case/Unicode on fresh fixture."""
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
assets=Path(__file__).resolve().parents[1]/"public"
host="aliases-fixture.test"
def route(r):
    u=urlsplit(r.request.url); p=assets/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not p.is_file() or not p.is_relative_to(assets): return r.abort()
    if p.name=="supabase.js": return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    return r.fulfill(path=p)
with sync_playwright() as w:
    b=w.webkit.launch()
    p=b.new_page()
    p.route("**/*",route);p.goto("https://"+host)
    p.wait_for_function("typeof sameRecordLabel==='function' && typeof S==='object'")
    result=p.evaluate("""() => {
      const initial=JSON.stringify(S);
      const submit=(field,button,value)=>{document.getElementById(field).value=value;document.getElementById(button).click()};
      submit('apn','apa','DiDi');
      submit('gcn','gca','cOmIdA');
      submit('bnew','badd','arriendo');
      return [JSON.stringify(S)===initial,sameRecordLabel('MOTÓ','moto\\u0301'),sameRecordLabel('moto','motos')];
    }""")
    assert result==[True,True,False], result
    b.close()
    print("Aliases: no duplicate apps or categories and no data change.")
