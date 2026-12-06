"""Exercise the merged settings and real profile UI with synthetic auth only."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]/"public"
host="redesign-profile.test"
engine=os.environ.get("MOTO_ENGINE","webkit")
auth="""
 const profile = {id:'profile-fixture',email:'profile@example.invalid',user_metadata:{full_name:'Perfil de ejemplo'}};
 window.MotoCloud={
 currentUser:async()=>sessionStorage.getItem('profileFixture')?profile:null,
 signIn:async()=>{sessionStorage.setItem('profileFixture','1');return profile;},
 signUp:async()=>({needsConfirmation:true}),
 signOut:()=>sessionStorage.removeItem('profileFixture'),
 updateUser:async()=>profile,
 readAccount:async()=>({version:0,data:null}),
 writeAccount:async()=>{throw Error('No debería escribir ningún cambio');}
 };
"""
with sync_playwright() as pw:
    browser=pw.webkit.launch() if engine=="webkit" else pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
    for width,portable in [(320,False),(390,False),(390,True)]:
        page=browser.new_page(viewport={"width":width,"height":844},device_scale_factor=2,
                              color_scheme="dark",is_mobile=True,has_touch=True)
        page.set_default_timeout(8000)
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        def route(req):
            u=urlsplit(req.request.url)
            f=root/(u.path.removeprefix("/") or "index.html")
            if u.netloc!=host or not f.is_file() or f.parent!=root: return req.abort()
            if f.name=="supabase.js": return req.fulfill(body=auth,content_type="text/javascript")
            if portable and f.name=="index.html":
                return req.fulfill(body=f.read_text().replace('<html lang="es">','<html lang="es" data-portable="redesign-test">',1),
                                   content_type="text/html")
            return req.fulfill(path=f)
        page.route("**/*",route)
        page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        page.goto("https://"+host)
        trigger=page.locator("#settings-menu > summary")
        account=page.locator("[data-settings-route=cuenta]")
        panel=page.locator("#cloud-login")
        expect(trigger).to_have_attribute("aria-label","Ajustes · Sin sesión")
        expect(page.locator("#cloud-account-toggle")).to_be_hidden()
        assert trigger.locator(".settings-session-badge").is_visible()
        old_glyph=trigger.locator(".settings-session-badge").inner_html()
        trigger.click()
        expect(account).to_be_in_viewport(ratio=.9)
        expect(account).to_contain_text("Sin sesión")
        account.click()
        expect(panel).to_be_visible()
        expect(page.locator("#cloud-login-button")).to_be_visible()
        if portable:
            expect(page.locator("#cloud-sign-up")).to_be_hidden()
        else:
            expect(page.locator("#cloud-sign-up")).to_be_visible()
        page.locator("#cloud-email").fill("profile@example.invalid")
        page.locator("#cloud-password").fill("synthetic-not-a-secret")
        page.locator("#cloud-login-button").click()
        expect(trigger).to_have_attribute("aria-label","Ajustes · Sesión iniciada")
        assert trigger.locator(".settings-session-badge").inner_html()!=old_glyph
        expect(page.locator("#cloud-email")).to_be_hidden()
        expect(page.locator("#profile-management > summary")).to_be_visible()
        if not portable: page.wait_for_function("!busy")
        page.locator("#settings-dialog .d-back").click()
        expect(account).to_be_focused()
        expect(account).to_contain_text("Sesión iniciada")
        account.click()
        expect(page.locator("#profile-management > summary")).to_be_visible()
        expect(page.locator("#cloud-sign-out")).to_be_visible()
        page.locator("#cloud-sign-out").click()
        expect(trigger).to_have_attribute("aria-label","Ajustes · Sin sesión")
        expect(page.locator("#cloud-email")).to_be_visible()
        expect(page.locator("#cloud-password")).to_have_value("")
        page.locator("#cloud-password").fill("abandoned-test-draft")
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        expect(panel).to_be_hidden()
        expect(page.locator("#cloud-password")).to_have_value("")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not errors,errors
        print(engine,width,"portable" if portable else "web","session badges, login, role visibility, sign-out, focus and draft privacy verified")
        page.close()
    browser.close()
