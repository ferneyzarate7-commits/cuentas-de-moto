"""Synthetic two-device journey refresh including Safari Home Screen resume events."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os

from playwright.sync_api import expect, sync_playwright

repo = Path(__file__).resolve().parents[1]
public = repo / "public"
host = "moto-sync-audit4.test"


def route(request):
    url = urlsplit(request.request.url)
    if url.netloc != host:
        return request.abort()
    if url.path == "/supabase.js":
        return request.fulfill(content_type="text/javascript", body="""
          window.mockUser={id:'fake-first',email:'test@example.invalid'};
          window.mockRemote={version:1,data:{v3:1,s:{galon:16500},d:[],g:[],ax:['Pruebas']}};
          window.mockWrites=[];
          window.MotoCloud={
            currentUser:async()=>window.mockUser,
            signIn:async()=>window.mockUser,
            signOut:()=>{},
            readAccount:async()=>structuredClone(window.mockRemote),
            writeAccount:async(id,version,data)=>{
              if(version!==mockRemote.version) return null;
              mockWrites.push({id,version,data:structuredClone(data)});
              mockRemote={version:version+1,data:structuredClone(data)};
              return {version:version+1};
            }
          };
        """)
    file = public / (url.path[1:] or "index.html")
    return request.fulfill(path=file) if file.parent == public and file.is_file() else request.fulfill(status=404)


with sync_playwright() as pw:
    engine = os.environ.get("MOTO_TEST_ENGINE", "chromium")
    chromium = os.environ.get("CHROMIUM") or str(repo.parent / "moto-preview" / "chromium")
    browser = pw.webkit.launch() if engine == "webkit" else pw.chromium.launch(executable_path=chromium)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            timezone_id="America/Bogota", device_scale_factor=3)
    page.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
    page.clock.set_fixed_time(datetime(2026, 12, 5, 17, tzinfo=timezone.utc))
    page.route("**/*", route)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://{host}")
    page.wait_for_function("typeof revision!=='undefined' && revision===1 && !busy")
    page.locator('nav [data-t="reg"]').click()
    page.locator("#f").fill("2026-12-04")
    page.locator("#km").fill("34,5")
    page.locator("#h").fill("4,5")
    page.locator("#shift-toggle").click()
    page.locator("#shift-mode").check()
    page.locator("#shift-start-1").fill("05:00")
    page.locator("#shift-end-1").fill("11:00")
    page.locator("#shift-second").check()
    page.locator("#shift-start-2").fill("14:00")
    page.locator("#shift-end-2").fill("18:30")
    page.locator("#i_Didi").fill("120000")
    page.locator("#bonus-toggle").click()
    page.locator('[data-bonus-kind="weekly"]').click()
    page.locator("#bonus-amount").fill("1500")
    page.locator("#bonus-done").click()
    page.locator("#i_Didi").focus()

    def refresh(version, changes, event):
        page.evaluate(f"""() => {{
          mockRemote.version={version};
          {changes}
          {event}
        }}""")
        page.wait_for_function(f"revision==={version} && !busy")

    refresh(2, "mockRemote.data.s.galon=18500; mockRemote.data.k={'2026-12-03':{km:8,h:0.5}};",
            "document.dispatchEvent(new Event('visibilitychange'));")
    expect(page.locator("#f")).to_have_value("2026-12-04")
    expect(page.locator("#km")).to_have_value("34,5")
    expect(page.locator("#h")).to_have_value("10,5")
    expect(page.locator("#shift-end-2")).to_have_value("18:30")
    expect(page.locator("#shift-options")).to_be_visible()
    expect(page.locator("#i_Didi")).to_be_focused()
    expect(page.locator("#i_Didi")).to_have_value("$120.000")
    expect(page.locator('[data-bonus-app="Didi"]')).to_have_text("Bono semanal · $1.500")
    expect(page.locator("#journey-sync-conflict")).to_be_hidden()
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "pending")
    assert page.evaluate("S.s.galon===18500 && S.k['2026-12-03'].km===8 && !mockWrites.length")
    page.locator("#shift-mode").uncheck()
    expect(page.locator("#h")).to_have_value("4,5")

    refresh(3, "mockRemote.data.k['2026-12-04']={km:30,h:2}; mockRemote.data.d=[{f:'2026-12-04',id:42,app:'Didi',ing:35000,com:0,day:1}];",
            "window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));")
    expect(page.locator("#journey-sync-conflict")).to_contain_text("cambió en otro dispositivo")
    expect(page.locator("#i_Didi")).to_have_value("$120.000")
    page.locator("#addD").click()
    assert page.evaluate("mockWrites.length===0 && S.d[0].ing===35000")
    page.locator("#journey-keep-draft").click()
    expect(page.locator("#journey-sync-conflict")).to_be_hidden()
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "pending")
    assert page.evaluate("mockWrites.length===0")
    page.locator("#addD").click()
    page.wait_for_function("revision===4 && !busy")
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "saved")
    assert page.evaluate("mockWrites.length===1 && mockWrites[0].version===3 && mockRemote.data.d[0].ing===121500 && mockRemote.data.d[0].appBonuses[0].kind==='weekly' && mockRemote.data.k['2026-12-03'].km===8")

    page.locator("#km").fill("35")
    refresh(5, "mockRemote.data.d=[]; delete mockRemote.data.k['2026-12-04']; delete mockRemote.data.x['2026-12-04'];",
            "window.dispatchEvent(new Event('focus'));")
    expect(page.locator("#journey-sync-conflict")).to_contain_text("se borró")
    expect(page.locator("#km")).to_have_value("35")
    page.locator("#journey-use-remote").click()
    expect(page.locator("#journey-sync-conflict")).to_be_hidden()
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "new")
    expect(page.locator("#addD")).to_have_text("Guardar jornada")
    expect(page.locator("#km")).to_have_value("")
    assert page.evaluate("mockWrites.length===1")

    page.locator("#toggle-journey-apps").click()
    page.locator("#i_Pruebas").fill("6543")
    refresh(6, "mockRemote.data.ax=[];", "window.dispatchEvent(new Event('focus'));")
    expect(page.locator("#journey-sync-conflict")).to_contain_text("Pruebas: 6543")
    expect(page.locator("#journey-keep-draft")).to_be_disabled()
    page.evaluate("$('cloud-sign-out').click()")
    page.wait_for_function("cloudUser===null")
    expect(page.locator("#journey-sync-conflict")).to_be_hidden()
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "new")
    expect(page.locator("#f")).to_have_value("2026-12-05")
    expect(page.locator("#i_Didi")).to_have_value("")
    page.evaluate("""() => {
       mockUser={id:'fake-second',email:'second@example.invalid'};
       mockRemote={version:7,data:{v3:1,s:{galon:19900},d:[],g:[]}};
       $('cloud-login').hidden=false;
       $('cloud-email').value=mockUser.email;
       $('cloud-password').value='fake-password';
       $('cloud-login-button').click();
    }""")
    page.wait_for_function("cloudUser?.id==='fake-second' && revision===7 && !busy")
    expect(page.locator("#journey-sync-conflict")).to_be_hidden()
    expect(page.locator("#addD")).to_have_attribute("data-save-state", "new")
    expect(page.locator("#i_Didi")).to_have_value("")
    assert page.evaluate("S.s.galon===19900 && mockWrites.length===1")
    assert not errors,errors
    browser.close()

print(f"{engine}: resume, raw fields, shift UI, concurrent update/deletion, revision writes and account isolation OK.")
