"""Serve public shell on loopback. Never contacts the live app or its API."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os,shutil,socket
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]/"public"
class Static(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.server.unreachable:
            self.connection.shutdown(socket.SHUT_RDWR);self.close_connection=True;return
        if self.path.startswith("/supabase.js?"):
            body=b"window.MotoCloud={currentUser:async()=>null};"
            self.send_response(200); self.send_header("Content-Type","text/javascript");self.end_headers(); self.wfile.write(body); return
        if self.path=="/private-account-test":
            self.send_response(200); self.send_header("Content-Type","application/json");self.end_headers();self.wfile.write(b'{"fakePrivate":true}'); return
        if self.path=="/" and self.server.deny:
            self.send_response(403);self.end_headers();self.wfile.write(b"Acceso simulado denegado");return
        super().do_GET()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Static,directory=root))
server.deny=False
server.unreachable=False
thread=Thread(target=server.serve_forever,daemon=True);thread.start()
url=f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as w:
    engine=os.environ.get("MOTO_ENGINE","webkit")
    b=w.webkit.launch() if engine=="webkit" else w.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    ctx=b.new_context()
    p=ctx.new_page()
    p.goto(url)
    p.wait_for_function("navigator.serviceWorker.controller!==null",timeout=20000)
    assert p.evaluate("""async()=>{const cache=await caches.open((await caches.keys()).find(k=>k.startsWith('mimoto-shell:')));
        const paths=(await cache.keys()).map(r=>new URL(r.url).pathname);
        return paths.includes('/')&&paths.includes('/sync.js')&&!paths.includes('/jsqr-1.4.0.js')&&!paths.includes('/cuentas-portatil.html');}""")
    assert p.evaluate("async()=> (await (await fetch('/private-account-test')).json()).fakePrivate")
    assert not p.evaluate("async()=>Boolean(await caches.match('/private-account-test'))")
    # A server denial is not replaced with the cached entry.
    server.deny=True
    assert p.goto(url).status==403
    server.deny=False
    p.goto(url)
    p.wait_for_function("!canLockLocalWrites||Boolean(localWriteLease?.release)")
    assert p.evaluate("()=>{S.wallets=[{name:'Prueba',balance:12345}];return save({requireLocal:true});}")
    server.unreachable=True
    p.close()
    p=ctx.new_page()
    p.goto(url)
    expect(p.locator("meta[name=app-version]")).to_have_attribute("content","1.10")
    assert p.evaluate("S.wallets[0].balance===12345")
    assert p.evaluate("async()=>await fetch('/private-account-test').then(()=>false,()=>true)")
    print(engine,"PASS cold offline from prewarmed shell, financial data only in local store, no API cache, online denial respected")
    b.close()
server.shutdown()
