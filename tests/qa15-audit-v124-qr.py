"""New 1.24 QR identity and local draft guards, synthetic QR fixtures only."""
import os
import struct
import zlib
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

assets=Path(__file__).resolve().parents[1]/"public"
host="cobrar-audit-124.test"

QR_MATRIX = ['111111100000101111111', '100000100010101000001', '101110101100101011101', '101110101010001011101', '101110101110101011101', '100000101111001000001', '111111101010101111111', '000000001100000000000', '101111100101001111100', '100100011001101011000', '011011101010110000011', '011000010101100000010', '111111110100101101101', '000000001010101111100', '111111100001000000011', '100000101010001101011', '101110101011010011110', '101110101010101110100', '101110101010110110100', '100000100000110110101', '111111101100110100000']

QR_ALT = ['1111111010010000001111111', '1000001000001000101000001', '1011101001000101101011101', '1011101010100011101011101', '1011101011101110101011101', '1000001010110111001000001', '1111111010101010101111111', '0000000011011010000000000', '1000101110001111111111001', '0110100001000000001011100', '0001011001100111001010101', '1001100010111101100010101', '1110011100101100000110011', '1111010001000110111011101', '0011111011000000111101110', '0001000111101010001100101', '1100111000110111111111110', '0000000010001000100010110', '1111111011011111101011010', '1000001001010101100011000', '1011101011001100111110000', '1011101000100110011101101', '1011101000100001101011010', '1000001000001011100101111', '1111111011010110001111001']

def png(size, readable=True, accent=None, light=True, matrix=QR_MATRIX):
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    def value(x,y):
        if not readable: return 245
        n=len(matrix)
        row=y*(n+8)//size-4
        col=x*(n+8)//size-4
        return 0 if 0<=row<n and 0<=col<n and matrix[row][col]=='1' else 255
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
    browser=w.webkit.launch()
    for width,theme in ((320,"dark"),(402,"dark"),(430,"light")):
        p=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,color_scheme=theme)
        p.route("**/*",route)
        p.goto(f"https://{host}/")
        start=p.evaluate("JSON.stringify(S)")
        opener=p.locator("#cobrar-open")
        opener.tap()
        expect(p.locator("#cobrar-import")).to_be_enabled()
        import_file(p,png(160))
        expect(p.locator("#cobrar-status")).to_have_text("QR guardado.")
        p.locator("#cobrar-manage").tap()
        editor=p.locator("#cobrar-text-editor > summary")
        name=p.locator("#cobrar-holder-input")
        key=p.locator("#cobrar-key-input")
        editor.tap()
        name.fill("Titular ejemplo A")
        key.fill("LLAVE-FICTICIA-A")
        p.locator("#cobrar-save-text").tap()
        expect(p.locator("#cobrar-art-key")).to_have_text("Llave · LLAVE-FICTICIA-A")
        p.locator("#cobrar-manage").tap()
        editor.tap()
        name.fill("Borrador privado")
        key.fill("BORRADOR-FICTICIO")
        p.locator("#cobrar-manage").tap()
        p.locator("#cobrar-manage").tap()
        editor.tap()
        expect(name).to_have_value("Borrador privado")
        expect(key).to_have_value("BORRADOR-FICTICIO")
        p.keyboard.press("Escape")
        expect(p.locator("#cobrar-qr")).to_be_hidden()
        opener.tap()
        expect(p.locator("#cobrar-art-key")).to_have_text("Llave · LLAVE-FICTICIA-A")
        p.locator("#cobrar-manage").tap()
        editor.tap()
        expect(name).to_have_value("Borrador privado")
        expect(key).to_have_value("BORRADOR-FICTICIO")
        import_file(p,b"invalid replacement")
        expect(p.locator("#cobrar-status")).to_contain_text("PNG o JPG")
        expect(p.locator("#cobrar-art-key")).to_have_text("Llave · LLAVE-FICTICIA-A")
        new_qr=png(176,matrix=QR_ALT)
        import_file(p,new_qr)
        expect(p.locator("#cobrar-status")).to_contain_text("Revisa el nombre y la llave")
        expect(p.locator("#cobrar-art-holder")).to_have_text("Escanea para pagar")
        expect(p.locator("#cobrar-art-key")).to_be_hidden()
        assert p.locator("#cobrar-image").evaluate("async e=>Array.from(new Uint8Array(await (await fetch(e.src)).arrayBuffer()))")==list(new_qr)
        p.locator("#cobrar-manage").tap()
        editor.tap()
        expect(name).to_have_value("")
        expect(key).to_have_value("")
        p.locator("#cobrar-close").click()
        p.reload()
        opener.tap()
        expect(p.locator("#cobrar-art-holder")).to_have_text("Escanea para pagar")
        expect(p.locator("#cobrar-art-key")).to_be_hidden()
        assert p.evaluate("JSON.stringify(S)")==start
        print(width,theme,"PASS: reemplazo limpio, importación fallida intacta, borrador por banco sin guardar",flush=True)
        p.close()
    browser.close()
