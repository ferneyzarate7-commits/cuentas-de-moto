"""Failure injection against a fake, isolated account and its local cache."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright
root=Path(__file__).resolve().parents[1]/"public"
host="moto-qa-integrity.test"
with sync_playwright() as w:
    browser=w.webkit.launch()
    for width,theme in ((320,"dark"),(390,"dark"),(390,"light")):
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota")
        p.clock.set_fixed_time(datetime(2026,12,9,16,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        def route(r):
            u=urlsplit(r.request.url); f=root/(u.path.lstrip("/") or "index.html")
            if u.netloc!=host or not f.is_file() or f.parent!=root: return r.abort()
            if f.name=="supabase.js": return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
            r.fulfill(path=f)
        p.route("**/*",route)
        p.goto("https://"+host)
        # WebKit grants the app's real local-write lease asynchronously.
        # A seeded baseline is required before injecting failures.
        p.wait_for_function("!canLockLocalWrites || Boolean(localWriteLease?.release)")
        p.evaluate("""()=>{
          S.vehicleObligations=[{id:'one',name:'SOAT',date:'2027-01-26',amount:370000}];
          S.wallets=[{name:'Nequi',balance:180000}];
          S.d=[{id:1,f:'2026-12-09',app:'Didi',ing:100000,com:0,day:1}];
          all();
          if(!save({requireLocal:true}))throw Error("No se pudo guardar la base sintética de la prueba");
          resetUndoBaseline();
          window.baseline=localStorage.getItem(cacheKey);
          window.good=()=>{const candidate=JSON.parse(baseline).data; candidate.d[0].ing=125000; return candidate;};
          window.rejectWrite=()=>{
            window.originalPut=Storage.prototype.setItem;
            Storage.prototype.setItem=function(key,value){if(key===cacheKey)throw new DOMException('QA','QuotaExceededError'); return originalPut.call(this,key,value);};
          };
          window.allowWrite=()=>{Storage.prototype.setItem=originalPut};
        }""")
        p.on("dialog",lambda d:d.accept())
        p.evaluate("""()=>{
          const candidate=good();candidate.vehicleObligations=[null];
          $('imp').value=JSON.stringify(candidate);$('impb').click();
        }""")
        expect(p.locator("#backup-import-status")).to_contain_text("obligaciones de la moto")
        assert p.evaluate("S.d[0].ing===100000 && localStorage.getItem(cacheKey)===baseline")
        p.evaluate("""()=>{
          const before=buildBud;
          buildBud=()=>{if(S.d[0]?.ing===125000)throw Error("QA render failure");return before();};
          $('imp').value=JSON.stringify(good());$('impb').click();buildBud=before;
        }""")
        expect(p.locator("#backup-import-status")).to_contain_text("datos incompatibles")
        assert p.evaluate("S.d[0].ing===100000 && localStorage.getItem(cacheKey)===baseline")
        p.evaluate("()=>{rejectWrite();$('impb').click();}")
        expect(p.locator("#backup-import-status")).to_contain_text("tus registros anteriores siguen intactos")
        assert p.evaluate("S.d[0].ing===100000 && localStorage.getItem(cacheKey)===baseline && !undoSnapshot")
        p.evaluate("()=>{allowWrite();$('impb').click();}")
        expect(p.locator("#backup-import-status")).to_contain_text("Respaldo restaurado")
        p.reload()
        assert p.evaluate("S.d[0].ing===125000 && S.wallets[0].balance===180000")
        p.evaluate("""()=>{
          window.rejectWrite=()=>{window.originalPut=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('QA','QuotaExceededError');};};
          window.allowWrite=()=>{Storage.prototype.setItem=originalPut};
          $('obn').value='one';loadOb();$('obb').value='25.50';
          $('obb').dispatchEvent(new Event('input',{bubbles:true}));$('obs').click();
        }""")
        expect(p.locator("#msg")).to_contain_text("monto en pesos enteros")
        assert p.evaluate("S.vehicleObligations[0].amount===370000")
        p.evaluate("""()=>{rejectWrite();$('obb').value='450.000';$('obs').click();}""")
        expect(p.locator("#msg")).to_contain_text("No se guardó la obligación")
        assert p.evaluate("S.vehicleObligations[0].amount===370000 && $('obb').value==='450.000'")
        p.evaluate("()=>$('delete-obligation').click()")
        expect(p.locator("#msg")).to_contain_text("No se eliminó la obligación")
        assert p.evaluate("S.vehicleObligations.length===1")
        p.evaluate("()=>{allowWrite();$('obs').click();}")
        p.reload()
        assert p.evaluate("S.vehicleObligations[0].amount===450000 && S.d[0].ing===125000")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        p.close()
        print("PASS restore and obligations",width,theme,flush=True)
    context=browser.new_context(timezone_id="America/Bogota")
    context.route("**/*",route)
    first=context.new_page()
    first.goto("https://"+host)
    first.wait_for_function("!canLockLocalWrites || Boolean(localWriteLease?.release)")
    assert first.evaluate("()=>{S.g=[];return save({requireLocal:true});}")
    second=context.new_page()
    second.goto("https://"+host)
    change="""id=>{
      const before=S;
      S={...S,g:[...S.g,{id,f:iso(new Date()),c:'Gasolina',v:10000}]};
      if(save({requireLocal:true}))return true;
      S=before;
      return false;
    }"""
    assert first.evaluate(change,101)
    assert not second.evaluate(change,102), "stale tab must not overwrite the stored expense"
    assert second.evaluate("lastStatusMessage.includes('Otra pestaña')")
    assert first.evaluate("JSON.parse(localStorage.getItem(cacheKey)).data.g.map(e=>e.id)")==[101]
    first.close()
    second.reload()
    second.wait_for_function("!canLockLocalWrites || Boolean(localWriteLease?.release)")
    assert second.evaluate(change,102)
    second.reload()
    assert second.evaluate("S.g.map(e=>e.id)")==[101,102]
    print("PASS stale-tab save is blocked, reload permits retry, neither expense is lost")
    browser.close()
