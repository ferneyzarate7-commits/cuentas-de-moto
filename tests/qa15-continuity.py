"""QA15: local browser exclusivity, accounting cutover and offline export with fake data."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from datetime import datetime, timezone
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]/"public"
host="moto-qa15-continuity.test"
clock=datetime(2026,12,9,16,tzinfo=timezone.utc)
def route(r):
    u=urlsplit(r.request.url); f=root/(u.path.lstrip("/") or "index.html")
    if u.netloc!=host or f.parent!=root or not f.is_file(): return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    return r.fulfill(path=f)

with sync_playwright() as pw:
    engine=os.getenv("MOTO_ENGINE","webkit")
    b=pw.webkit.launch() if engine=="webkit" else pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    ctx=b.new_context(viewport={"width":320,"height":844},is_mobile=True,has_touch=True,color_scheme="dark",timezone_id="America/Bogota")
    ctx.route("**/*",route)
    def boot():
        p=ctx.new_page()
        p.clock.set_fixed_time(clock)
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.goto("https://"+host)
        return p
    p=boot()
    assert p.evaluate("canLockLocalWrites"), "This HTTPS QA run must actually exercise Web Locks"
    p.wait_for_function("Boolean(localWriteLease?.release)")
    assert p.evaluate("""()=>{
      const f=iso(new Date());S.openingBalances={'2026-12':100000};
      S.d=[{id:1,f,app:'Didi',ing:105000,com:10000}];S.g=[];S.b.e=[];
      S.wallets=[{name:'Nequi',balance:195000}];all();
      return save({requireLocal:true});
    }""")
    expect(p.locator("#in")).to_have_text("$195.000")
    second=boot()
    assert second.evaluate("localWriteLease!==null && !localWriteLease.release")
    assert not second.evaluate("save({requireLocal:true})")
    expect(second.locator("#sync-recovery")).to_be_visible()
    expect(second.locator("#sync-recovery-detail")).to_contain_text("Otra pestaña")
    expect(second.locator("#cst")).to_have_attribute("data-sync-state","conflict")
    assert p.evaluate("JSON.parse(localStorage.getItem(cacheKey)).data.d.length") == 1
    # Closing the owner releases the actual browser lock (not a mocked callback).
    p.close()
    p=second
    p.wait_for_function("Boolean(localWriteLease?.release)")
    # Flush through the real reset controls; opening/closing Settings is UI-only.
    p.evaluate("""()=>{
      $('reset-scope').value='activity';
      $('reset-data').click();
    }""")
    expect(p.locator("#reset-warning")).to_contain_text("Disponible antes y después: $195.000")
    p.evaluate("""()=>{
      $('reset-word').value='BORRAR';$('reset-word').dispatchEvent(new Event('input'));$('reset-confirm').click();
    }""")
    expect(p.locator("#reset-result")).to_contain_text("Datos limpiados")
    expect(p.locator("#in")).to_have_text("$195.000")
    assert p.evaluate("[S.d.length,S.wallets[0].balance,S.openingBalances['2026-12']]")==[0,195000,195000]
    p.reload()
    p.wait_for_function("Boolean(localWriteLease?.release)")
    assert p.evaluate("[S.d.length,S.wallets[0].balance,S.openingBalances['2026-12']]")==[0,195000,195000]
    # Warm the public empty template using exactly the same app function as idle prefetch.
    assert p.evaluate("async()=>Boolean(await getPortableTemplate())")
    ctx.set_offline(True)
    p.wait_for_function("!navigator.onLine")
    # Force the persistent versioned cache path, not just the in-memory template.
    p.evaluate("templateMemory=null")
    with TemporaryDirectory() as d:
        with p.expect_download() as pending:
            p.evaluate("$('export-json').click()")
        jsonfile=Path(d)/"respaldo.json"
        pending.value.save_as(jsonfile)
        assert json.loads(jsonfile.read_text())["openingBalances"]["2026-12"]==195000
        with p.expect_download() as pending:
            p.evaluate("$('export-full').click()")
        exported=Path(d)/"respaldo.html"
        pending.value.save_as(exported)
        assert 'data-portable="' in exported.read_text()
        assert '"2026-12":195000' in exported.read_text()
        # Even when a browser cannot open a file picker offline, paste/restore
        # the JSON from the backup through the same confirmation and validator.
        modified=json.loads(jsonfile.read_text())
        modified["openingBalances"]["2026-12"]=200000
        p.once("dialog",lambda dialog:dialog.accept())
        p.evaluate("""contents=>{$("imp").value=contents;$("impb").click();}""",json.dumps(modified))
        expect(p.locator("#backup-import-status")).to_contain_text("Respaldo restaurado")
        expect(p.locator("#in")).to_have_text("$200.000")
        # Playwright WebKit's offline emulation can block filesystem reads.
        # Verify the file picker separately, without simulated airplane mode.
        ctx.set_offline(False)
        p.wait_for_function("navigator.onLine")
        p.evaluate("""contents=>{
          const transfer=new DataTransfer();
          transfer.items.add(new File([contents],"respaldo.json",{type:"application/json"}));
          const picker=$("backup-json-file");
          picker.files=transfer.files;
          picker.dispatchEvent(new Event("change"));
        }""",jsonfile.read_text())
        expect(p.locator("#backup-import-status")).to_contain_text("Archivo cargado")
        assert json.loads(p.locator("#imp").input_value())["openingBalances"]["2026-12"]==195000
        expect(p.locator("#in")).to_have_text("$200.000")
    print(engine,"Web Lock exclusivo, corte de caja preservado, JSON y HTML versionado sin conexión verificados")
    b.close()
