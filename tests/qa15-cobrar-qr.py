"""Synthetic image display; no real payment codes or accounts."""
import os
import struct
import zlib
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

assets=Path(__file__).resolve().parents[1]/"public"
host="cobrar-qa.test"

QR_MATRIX = ['111111100000101111111', '100000100010101000001', '101110101100101011101', '101110101010001011101', '101110101110101011101', '100000101111001000001', '111111101010101111111', '000000001100000000000', '101111100101001111100', '100100011001101011000', '011011101010110000011', '011000010101100000010', '111111110100101101101', '000000001010101111100', '111111100001000000011', '100000101010001101011', '101110101011010011110', '101110101010101110100', '101110101010110110100', '100000100000110110101', '111111101100110100000']

def png(size, readable=True, accent=None, light=True):
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    def value(x,y):
        if not readable: return 245
        row=y*29//size-4
        col=x*29//size-4
        return 0 if 0<=row<21 and 0<=col<21 and QR_MATRIX[row][col]=='1' else 255
    def color(x,y):
        rim=min(x,y,size-x-1,size-y-1)
        if rim<10 and not light: return (22,29,40)
        if accent and 5<=rim<10 and (x+y)%31<20: return accent
        if accent and light and value(x,y)==255: return (246,245,242)
        return (value(x,y),)*3
    pixels=b"".join(b"\x00"+bytes(c for x in range(size) for c in color(x,y)) for y in range(size))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(pixels))+chunk(b"IEND",b"")

def route(r):
    if r.request.url.startswith("blob:"): return r.continue_()
    u=urlsplit(r.request.url)
    f=assets / (u.path.lstrip("/") or "index.html")
    if u.netloc!=host or not f.is_file() or not f.is_relative_to(assets): return r.abort()
    if f.name=="supabase.js": return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    r.fulfill(path=f)

def import_file(p,buffer):
    if p.locator("#cobrar-manage").is_visible() and p.locator("#cobrar-manage-panel").is_hidden():
        p.locator("#cobrar-manage").click()
    with p.expect_file_chooser() as chooser:
        p.locator("#cobrar-replace" if p.locator("#cobrar-manage").is_visible() else "#cobrar-import").click()
    chooser.value.set_files({"name":"fixture.png","mimeType":"image/png","buffer":buffer})

with sync_playwright() as w:
    engine=os.getenv("MOTO_ENGINE","webkit")
    browser=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    for width,theme in ((320,"dark"),(402,"dark"),(402,"light")):
        p=browser.new_page(viewport={"width":width,"height":740},is_mobile=True,has_touch=True,color_scheme=theme)
        p.route("**/*",route)
        errors=[]; p.on("pageerror",lambda err: errors.append(str(err)))
        requests=[]; p.on("request",lambda request: requests.append((request.method,request.url)))
        p.goto(f"https://{host}/")
        p.wait_for_function("document.querySelector('#in').textContent.includes('$')")
        open_btn=p.get_by_role("button",name="Cobrar por QR")
        expect(open_btn).to_be_visible()
        assert open_btn.evaluate("""e=>{
          const r=e.getBoundingClientRect();
          const moto=document.querySelector('#moto-trigger').getBoundingClientRect();
          const settings=document.querySelector('#settings-menu > summary').getBoundingClientRect();
          return !e.textContent.trim() && e.querySelector('svg[aria-hidden="true"]')
            && r.right<=moto.left && moto.right<=settings.left
            && settings.right<=innerWidth && r.width>=44 && r.height>=44;
        }""")
        assert p.evaluate("document.documentElement.scrollWidth===innerWidth")
        p.locator('nav [data-t="reg"]').click()
        expect(open_btn).to_be_hidden()
        p.locator('nav [data-t="ini"]').click()
        open_btn.tap()
        dialog=p.get_by_role("dialog",name="Cobrar por QR")
        expect(dialog).to_be_visible()
        expect(p.get_by_role("heading",name="Disponible del mes")).to_have_count(0)
        expect(dialog.get_by_role("img")).to_have_count(0)
        assert dialog.evaluate("e=>e.getBoundingClientRect().width===innerWidth && e.scrollWidth===innerWidth")
        expect(p.locator("#cobrar-import")).to_be_enabled()
        expect(p.locator("#cobrar-empty-title")).to_have_text("QR de Nequi")
        expect(p.locator("#cobrar-empty")).to_be_visible()
        expect(p.locator("#cobrar-manage")).to_be_hidden()
        assert not [r for r in requests if "jsqr" in r[1]]
        requests.clear()
        before=p.evaluate("JSON.stringify(S)")
        import_file(p,b"not-png")
        expect(p.locator("#cobrar-status")).to_contain_text("PNG o JPG")
        import_file(p,b"\x00"*(4*1024*1024+1))
        expect(p.locator("#cobrar-status")).to_contain_text("máximo 4 MB")
        import_file(p,png(100))
        expect(p.locator("#cobrar-status")).to_have_text("QR guardado.")
        expect(dialog.get_by_role("img",name="Código de cobro de Nequi")).to_be_visible()
        expect(dialog.get_by_role("button",name="Cerrar",exact=True)).to_be_visible()
        expect(dialog.get_by_text("Cuenta que recibe")).to_have_count(0)
        expect(dialog.get_by_text("Escanea desde la app de tu banco")).to_have_count(0)
        assert p.locator("#cobrar-image").evaluate("""e=>{
          const r=e.getBoundingClientRect(),style=getComputedStyle(e);
          return r.width>=innerWidth*.65&&Math.abs(r.height-r.width)<1&&style.objectFit==='contain';
        }""")
        assert dialog.evaluate("e=>e.scrollHeight<=e.clientHeight+1"),width
        assert dialog.evaluate("""e=>{
          const qr=e.querySelector('#cobrar-image').getBoundingClientRect(),
                close=e.querySelector('#cobrar-close').getBoundingClientRect(),
                tabs=e.querySelector('.cobrar-tabs').getBoundingClientRect(),
                manage=e.querySelector('#cobrar-manage').getBoundingClientRect(),
                modal=e.getBoundingClientRect();
          return close.bottom<qr.top && tabs.top>qr.bottom && manage.bottom<qr.top &&
            tabs.bottom<modal.bottom && modal.bottom-tabs.bottom<=20;
        }"""),width
        expect(dialog).to_have_attribute("data-paper","light")
        assert p.locator("#cobrar-image").evaluate("""e=>{
          const box=e.getBoundingClientRect(), dialog=e.closest('dialog');
          const frame=dialog.getBoundingClientRect();
          return Math.abs((box.top+box.bottom)/2-(frame.top+frame.bottom)/2)<18 &&
            getComputedStyle(dialog).backgroundImage.includes("radial-gradient") &&
            getComputedStyle(dialog).backgroundColor===(matchMedia('(prefers-color-scheme:dark)').matches ?
              getComputedStyle(document.body).backgroundColor:"rgb(246, 245, 241)") &&
            getComputedStyle(e).backgroundColor==="rgb(255, 255, 255)";
        }"""),width
        expect(p.locator("#cobrar-import")).to_be_hidden()
        expect(p.locator("#cobrar-manage-panel")).to_be_hidden()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        p.get_by_role("button", name="BBVA",exact=True).tap()
        expect(dialog.get_by_role("img")).to_have_count(0)
        art=png(120)
        import_file(p,art)
        expect(dialog.get_by_role("img",name="Código de cobro de BBVA")).to_be_visible()
        assert dialog.get_by_role("img").count()==1
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        expect(dialog).to_have_attribute("data-paper","light")
        expect(dialog).to_have_attribute("data-template","true")
        expect(p.locator("#cobrar-art-bank")).to_have_text("BBVA")
        expect(p.locator("#cobrar-art-holder")).to_have_text("Escanea para pagar")
        expect(p.locator("#cobrar-art-key")).to_be_hidden()
        assert dialog.evaluate("""e=>{
          const img=getComputedStyle(e.querySelector('#cobrar-image'));
          const frame=getComputedStyle(e.querySelector('.cobrar-image-frame'));
          const brush=getComputedStyle(e.querySelector('#cobrar-figure'),'::before');
          const shell=e.querySelector('.cobrar-shell');
          const top=getComputedStyle(shell,'::before'), bottom=getComputedStyle(shell,'::after');
          return [brush,top,bottom].every(p=>p.content!=='none' && p.maskImage!=='none' &&
              p.zIndex==='-1' && p.pointerEvents==='none') &&
            img.backgroundColor==='rgb(255, 255, 255)' &&
            frame.backgroundColor===img.backgroundColor && img.boxShadow==='none' &&
            parseFloat(frame.borderTopWidth)>=2 && parseFloat(frame.paddingTop)>=12;
        }""")
        assert p.locator("#cobrar-image").evaluate("async e=>Array.from(new Uint8Array(await (await fetch(e.src)).arrayBuffer()))")==list(art)
        assert dialog.evaluate("""e=>{
          const root=document.documentElement, before=root.getAttribute('data-theme');
          root.dataset.theme='light';
          const light=getComputedStyle(e).backgroundColor;
          root.dataset.theme='dark';
          const dark=getComputedStyle(e).backgroundColor;
          const match=dark===getComputedStyle(document.body).backgroundColor;
          const white=getComputedStyle(e.querySelector('#cobrar-image')).backgroundColor;
          if(before===null)root.removeAttribute('data-theme');else root.setAttribute('data-theme',before);
          return match && light!==dark && white==='rgb(255, 255, 255)';
        }""")
        p.locator("#cobrar-manage").click()
        p.locator("#cobrar-text-editor summary").click()
        p.locator("#cobrar-holder-input").fill("Titular de ejemplo")
        p.locator("#cobrar-key-input").fill("CLAVE-DE-MUESTRA")
        p.locator("#cobrar-save-text").click()
        expect(p.locator("#cobrar-art-holder")).to_have_text("Titular de ejemplo")
        expect(p.locator("#cobrar-art-key")).to_have_text("Llave · CLAVE-DE-MUESTRA")
        if os.getenv("MOTO_QR_PAPER_SHOT") and width==402 and theme=="dark":
            p.locator("#cobrar-close").click()
            open_btn.tap()
            expect(p.locator("#cobrar-art-key")).to_have_text("Llave · CLAVE-DE-MUESTRA")
            p.screenshot(path=os.environ["MOTO_QR_PAPER_SHOT"],animations="disabled")
        import_file(p,png(120,False))
        expect(p.locator("#cobrar-status")).to_contain_text("No encontramos un QR legible")
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        import_file(p,b"invalid replacement")
        expect(p.locator("#cobrar-status")).to_contain_text("PNG o JPG")
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        p.get_by_role("button", name="Nequi",exact=True).tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        expect(p.locator("#cobrar-art-bank")).to_have_text("Nequi")
        expect(p.locator("#cobrar-art-holder")).to_have_text("Escanea para pagar")
        if os.getenv("MOTO_QR_NEQUI_SHOT") and width==402 and theme=="dark":
            p.screenshot(path=os.environ["MOTO_QR_NEQUI_SHOT"],animations="disabled")
        expect(p.locator("#cobrar-art-key")).to_be_hidden()
        p.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(p.locator("#cobrar-image")).not_to_have_attribute("src",r".+")
        assert p.evaluate("JSON.stringify(S)")==before
        assert len([r for r in requests if "jsqr" in r[1]])==1,requests
        assert not [r for r in requests if not (r[1].startswith("blob:") or
                    (r[0]=="GET" and urlsplit(r[1]).path in {"/cuentas-portatil.html","/jsqr-1.4.0.js"}))],requests
        open_btn.tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        p.get_by_role("button", name="BBVA",exact=True).tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        p.locator("#cobrar-close").click()
        requests.clear()
        p.reload()
        open_btn.tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        expect(p.locator("#cobrar-art-holder")).to_have_text("Titular de ejemplo")
        expect(p.locator("#cobrar-art-key")).to_have_text("Llave · CLAVE-DE-MUESTRA")
        assert not [r for r in requests if "jsqr" in r[1]],requests
        p.locator("#cobrar-close").click()
        p.evaluate("window.originalQrProfile=K; K=K+'_other_synthetic_account';")
        open_btn.tap()
        expect(p.locator("#cobrar-import")).to_have_attribute("aria-label","Agregar QR de Nequi")
        expect(p.locator("#cobrar-import")).to_be_enabled()
        expect(dialog.get_by_role("img")).to_have_count(0)
        import_file(p,png(140,light=False))
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===140")
        expect(p.locator("#cobrar-art-holder")).to_have_text("Escanea para pagar")
        p.locator("#cobrar-close").click()
        # Backward compatibility: a pre-template record has bytes/type only.
        p.evaluate("""()=>new Promise((resolve,reject)=>{
          const request=indexedDB.open('mimoto-local-receiving-qr',1);
          request.onsuccess=()=>{
            const db=request.result,tx=db.transaction('codes','readwrite'),store=tx.objectStore('codes');
            const key=[K,'nequi'],get=store.get(key);
            get.onsuccess=()=>store.put({bytes:get.result.bytes,type:get.result.type},key);
            tx.oncomplete=()=>{db.close();resolve()};
            tx.onerror=()=>reject(tx.error);
          };
          request.onerror=()=>reject(request.error);
        })""")
        open_btn.tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===140")
        expect(dialog).not_to_have_attribute("data-template","true")
        expect(p.locator("#cobrar-art-heading")).to_be_hidden()
        p.locator("#cobrar-close").click()
        p.evaluate("K=window.originalQrProfile")
        open_btn.tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        p.locator("#cobrar-manage").click()
        assert dialog.evaluate("""e=>e.querySelector('#cobrar-manage-panel').getBoundingClientRect().bottom
                                     <=e.querySelector('#cobrar-image').getBoundingClientRect().top""")
        p.once("dialog", lambda d:d.dismiss())
        p.locator("#cobrar-remove").click()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===120")
        p.once("dialog", lambda d:d.accept())
        p.locator("#cobrar-remove").click()
        expect(p.locator("#cobrar-status")).to_contain_text("QR de BBVA retirado")
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        p.locator("#cobrar-close").click()
        p.reload()
        open_btn.tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        p.get_by_role("button",name="BBVA",exact=True).tap()
        expect(p.locator("#cobrar-empty-title")).to_have_text("QR de BBVA")
        expect(p.locator("#cobrar-figure")).to_be_hidden()
        p.get_by_role("button",name="Nequi",exact=True).tap()
        p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
        if os.getenv("MOTO_QR_SHOT") and width==402:
            p.screenshot(path=os.environ["MOTO_QR_SHOT"],animations="disabled")
        assert not errors, errors
        print(f"{engine} {width} {theme}: one local code, bank switch, lazy decoder, invalid replacement, privacy, remembered bank, confirmed removal OK.")
        p.close()
    p=browser.new_page()
    p.add_init_script("""const real=IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put=function(...args) {
          if(this.name==='codes') throw new DOMException('Disk full','QuotaExceededError');
          return real.apply(this,args);
        };""")
    p.route("**/*",route); p.goto(f"https://{host}/")
    p.get_by_role("button",name="Cobrar por QR").click()
    import_file(p,png(100))
    expect(p.locator("#cobrar-status")).to_contain_text("No se guardó el QR")
    expect(p.locator("#cobrar-figure")).to_be_hidden()
    print(f"{engine}: storage failure surfaced, no image presented as saved.")
    p.close()
    p=browser.new_page()
    p.route("**/*",route)
    blocked={"decoder":True}
    p.route("**/jsqr-1.4.0.js", lambda r:r.abort() if blocked["decoder"] else route(r))
    p.goto(f"https://{host}/")
    p.get_by_role("button",name="Cobrar por QR").click()
    import_file(p,png(100))
    expect(p.locator("#cobrar-status")).to_contain_text("No se pudo comprobar el QR")
    expect(p.locator("#cobrar-figure")).to_be_hidden()
    blocked["decoder"]=False
    import_file(p,png(100))
    p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
    p.evaluate("""()=>{
      const original=IDBObjectStore.prototype.delete;
      IDBObjectStore.prototype.delete=function(...args) {
        if(this.name==='codes') throw new DOMException('Mock delete failure','AbortError');
        return original.apply(this,args);
      };
    }""")
    p.locator("#cobrar-manage").click()
    p.once("dialog", lambda d:d.accept())
    p.locator("#cobrar-remove").click()
    expect(p.locator("#cobrar-status")).to_contain_text("La imagen anterior se conserva")
    p.wait_for_function("document.querySelector('#cobrar-image').naturalWidth===100")
    print(f"{engine}: unavailable decoder retries, failed removal leaves the original.")
    p.close()
    portable=browser.new_page()
    requests=[]
    portable.on("request",lambda request: requests.append(request.url))
    portable.route("**/*",route)
    portable.goto(f"https://{host}/cuentas-portatil.html")
    assert portable.evaluate("typeof window.jsQR")== "undefined"
    portable.get_by_role("button",name="Cobrar por QR").click()
    import_file(portable,png(100))
    expect(portable.locator("#cobrar-status")).to_have_text("QR guardado.")
    assert not [u for u in requests if not (u.startswith("blob:") or u.endswith("/cuentas-portatil.html"))],requests
    print(f"{engine}: portable decoder stays inactive until needed and imports without network.")
    browser.close()
