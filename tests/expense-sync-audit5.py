"""Audit 05: edits across devices preserve remote values and undo no balances."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import os

from playwright.sync_api import expect, sync_playwright

repo = Path(__file__).resolve().parents[1]
public = repo / "public"
host = "moto-expense-sync-audit5.test"


def route(request):
    url = urlsplit(request.request.url)
    if url.netloc != host:
        return request.abort()
    if url.path == "/supabase.js":
        return request.fulfill(content_type="text/javascript", body="""
          window.mockUser={id:'fake-first',email:'test@example.invalid'};
          window.mockRemote={version:1,data:{
            v3:1,s:{galon:16500},d:[],
            wallets:[{name:'Nequi',balance:85000}],
            g:[{id:101,f:'2026-12-03',c:'Gasolina',v:15000,wallet:'nequi',d:'Versión inicial'}]
          }};
          window.mockWrites=[];
          window.MotoCloud={
            currentUser:async()=>window.mockUser,
            signIn:async()=>window.mockUser,
            signOut:()=>{},
            readAccount:async(id)=>{
              if(id==='fake-second') return {version:9,data:{v3:1,s:{galon:20500},d:[],g:[]}};
              const reply=structuredClone(window.mockRemote);
              if(window.deferRead) await new Promise(resolve=>{window.releaseRead=resolve;});
              return reply;
            },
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
    page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, color_scheme="dark",
                            timezone_id="America/Bogota", device_scale_factor=3)
    page.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
    page.clock.set_fixed_time(datetime(2026, 12, 5, 17, tzinfo=timezone.utc))
    page.route("**/*", route)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://{host}")
    page.wait_for_function("typeof revision!=='undefined' && revision===1 && !busy")
    panel=page.locator("#expense-sync-conflict")
    note=page.locator("#expense-note")
    amount=page.locator("#gv")
    save=page.locator("#addG")

    def refresh(version, changes):
        page.evaluate(f"""() => {{
          mockRemote.version={version}; {changes}
          window.dispatchEvent(new PageTransitionEvent('pageshow',{{persisted:true}}));
        }}""")
        page.wait_for_function(f"revision==={version} && !busy")

    def open_record():
        if not page.locator("#t-gas").evaluate("(node)=>node.classList.contains('on')"):
            page.locator('nav [data-t="gas"]').click()
        page.locator('#t-gas [data-work-switch="history"]').click()
        page.locator('#hist .expense-row-menu summary').first.click()
        page.locator('#row-action-sheet').get_by_role('button',name='Editar gasto').click()

    open_record()
    expect(amount).to_have_value("$15.000")
    note.fill("Nota escrita en este dispositivo")
    refresh(2,"mockRemote.data.s.galon=18500;")
    expect(note).to_have_value("Nota escrita en este dispositivo")
    expect(note).to_be_focused()
    expect(panel).to_be_hidden()
    refresh(3,"mockRemote.data.g[0].v=22000; mockRemote.data.wallets[0].balance=78000;")
    expect(panel).to_contain_text("$22.000")
    expect(amount).to_have_value("$15.000")
    expect(note).to_have_value("Nota escrita en este dispositivo")
    save.click()
    assert page.evaluate("mockWrites.length===0 && S.g[0].v===22000 && S.wallets[0].balance===78000")
    page.locator("#expense-sync-review").click()
    expect(panel).to_be_hidden()
    expect(amount).to_have_value("$22.000")
    expect(note).to_have_value("Nota escrita en este dispositivo")
    assert page.evaluate("mockWrites.length===0")
    save.click()
    page.wait_for_function("revision===4 && !busy")
    assert page.evaluate("""mockWrites.length===1 && mockWrites[0].version===3 &&
        mockRemote.data.g[0].v===22000 && mockRemote.data.g[0].d==='Nota escrita en este dispositivo' &&
        mockRemote.data.wallets[0].balance===78000""")

    open_record()
    note.fill("Pendiente de revisar")
    refresh(5,"mockRemote.data.g[0].d='Nota de la nube';")
    page.locator("#expense-sync-load").click()
    expect(note).to_have_value("Nota de la nube")
    expect(panel).to_be_hidden()
    assert page.evaluate("mockWrites.length===1")

    note.fill("Conservar lo escrito")
    refresh(6,"mockRemote.data.g=[];mockRemote.data.wallets[0].balance=100000;")
    expect(panel).to_contain_text("se borró")
    expect(note).to_have_value("Conservar lo escrito")
    save.click()
    assert page.evaluate("mockWrites.length===1 && !S.g.length && S.wallets[0].balance===100000")
    page.locator("#expense-sync-review").click()
    expect(panel).to_be_hidden()
    expect(save).to_have_text("Guardar gasto")
    expect(note).to_have_value("Conservar lo escrito")
    assert page.evaluate("mockWrites.length===1 && !S.g.length")
    save.click()
    page.wait_for_function("revision===7 && !busy")
    assert page.evaluate("mockRemote.data.g.length===1 && mockRemote.data.g[0].id!==101 && mockRemote.data.wallets[0].balance===78000")

    open_record()
    refresh(8,"mockRemote.data.g[0].v=24000; mockRemote.data.wallets[0].balance=76000;")
    expect(amount).to_have_value("$24.000")
    expect(panel).to_be_hidden()
    note.fill("Borrador privado de primera cuenta")
    refresh(9,"mockRemote.data.g[0].v=21000;")
    expect(panel).to_be_visible()
    page.evaluate("""()=>{
      mockRemote.version=10;
      deferRead=true;
      window.dispatchEvent(new Event('focus'));
    }""")
    page.wait_for_function("busy && typeof releaseRead === 'function'")
    page.evaluate("""()=>{
      activateCloudUser({id:'fake-second',email:'different@example.invalid'});
      releaseRead();
    }""")
    page.wait_for_function("cloudUser?.id==='fake-second' && revision===9 && !busy")
    assert page.evaluate("!S.g.length && S.s.galon===20500")
    expect(panel).to_be_hidden()
    expect(note).to_have_value("")
    expect(amount).to_have_value("")
    assert not errors, errors
    print(f"{engine}: CAS, note-only rebase, wallet stability, explicit reload/deletion and account isolation OK.")
    browser.close()
