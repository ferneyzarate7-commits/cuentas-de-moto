"""Compact dock, keyboard focus, navigation memory and Home presentation."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]/"public"
host="moto-108-dock.test"
def route(r,inset):
    u=urlsplit(r.request.url)
    f=root/(u.path.lstrip("/") or "index.html")
    if u.hostname!=host or not f.is_relative_to(root) or not f.is_file():return r.abort()
    if f.name=="supabase.js":
        return r.fulfill(body="window.MotoCloud={currentUser:async()=>null};",content_type="application/javascript")
    if f.suffix==".css":
        # Use a native-like initial inset, not a runtime variable change.
        css=f.read_text().replace("--moto-dock-safe:env(safe-area-inset-bottom,0px)",f"--moto-dock-safe:{inset}px")
        return r.fulfill(body=css,content_type="text/css")
    r.fulfill(path=f)

with sync_playwright() as w:
 b=w.webkit.launch()
 for width,height,inset,theme in [(320,720,0,"dark"),(390,844,34,"dark"),(402,874,34,"dark"),(430,932,34,"light"),(620,820,0,"light"),(812,375,21,"dark")]:
    p=b.new_page(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,color_scheme=theme,timezone_id="America/Bogota",reduced_motion="reduce")
    p.clock.set_fixed_time(datetime(2026,12,12,13,tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
    p.route("**/*",lambda r:route(r,inset))
    errors=[];p.on("pageerror",lambda err:errors.append(str(err)))
    p.goto("https://"+host)
    nav=p.locator("body > nav[aria-label]")
    expect(nav.locator("button")).to_have_count(5)
    p.evaluate("document.fonts.ready.then(()=>true)")
    assert nav.evaluate("""e=>[...e.children].every(b=>{let r=b.getBoundingClientRect();return r.width>=44&&r.height>=44&&r.bottom<=innerHeight;})""")
    if width<760:
        geom=nav.evaluate("""e=>{
          const r=e.getBoundingClientRect(),pseudo=getComputedStyle(e,'::after');
          const card=document.querySelector('#t-ini .home-summary').getBoundingClientRect();
          const first=e.firstElementChild.getBoundingClientRect(),last=e.lastElementChild.getBoundingClientRect();
          return {left:r.left,width:r.width,viewport:innerWidth,height:r.height,inset:innerHeight-r.bottom,
            safeHeight:parseFloat(pseudo.height),safeColor:pseudo.backgroundColor,
            pageColor:getComputedStyle(document.body).backgroundColor,radius:getComputedStyle(e).borderRadius,
            sideOffsets:[first.left-card.left,last.right-card.right],
            buttons:[...e.children].map(b=>{
              const l=b.querySelector('.nav-label'),br=b.getBoundingClientRect(),range=document.createRange();
              range.selectNodeContents(l);
              const fragments=[...range.getClientRects()].filter(x=>x.width>0);
              return {text:l.innerText,width:br.width,height:br.height,fragments:fragments.length,contained:fragments.every(x=>
                x.left>=br.left-.5&&x.right<=br.right+.5&&x.top>=br.top-.5&&x.bottom<=br.bottom+.5)};
            })};
        }""")
        assert abs(geom["left"])<.5 and abs(geom["width"]-geom["viewport"])<.5 and abs(geom["height"]-46)<.5,geom
        assert abs(geom["inset"]-inset)<.5 and abs(geom["safeHeight"]-inset)<.5,geom
        assert all(abs(offset)<1 for offset in geom["sideOffsets"]),geom
        assert geom["safeColor"]==geom["pageColor"] and geom["radius"]=="0px",geom
        assert max(x["width"] for x in geom["buttons"])-min(x["width"] for x in geom["buttons"])<1,geom
        assert all(1<=x["fragments"]<=2 and x["contained"] for x in geom["buttons"]),geom
        # A narrower label (or wider fallback font) can require two lines.
        # Keep both baselines inside the unchanged 44px touch target.
        forced=p.add_style_tag(content="html body > nav[aria-label] > button:last-child .nav-label{width:43px;max-width:43px;font:700 11px/1.05 monospace!important}")
        wrapped=nav.locator("button").last.evaluate("""b=>{
          const range=document.createRange();range.selectNodeContents(b.querySelector('.nav-label'));
          const bounds=b.getBoundingClientRect(),lines=[...range.getClientRects()].filter(x=>x.width>0);
          return [lines.length,lines.every(x=>x.left>=bounds.left-.5&&x.right<=bounds.right+.5&&
           x.top>=bounds.top-.5&&x.bottom<=bounds.bottom+.5)];
        }""")
        assert wrapped==[2,True],wrapped
        forced.evaluate("e=>e.remove()")
        if inset:
            assert p.evaluate("""()=>document.elementFromPoint(innerWidth/2,innerHeight-1).closest('nav')!==null""")
        p.evaluate("""()=>{
          S.openingBalances={'2026-12':10050};
          S.b.cat={Arriendo:200000};S.b.payDays={Arriendo:20};
          S.d=[{id:33,f:'2026-12-12',app:'Didi',ing:1400,com:.51,day:1}];all();
        }""")
        expect(p.locator("#home-balance-rounding")).to_be_hidden()
        expect(p.locator("#in")).to_have_text("$11.000")
        balance_geometry=p.locator(".balance-equation").evaluate("""e=>{let [a,b]=e.children;
          const r=a.getBoundingClientRect(),s=b.getBoundingClientRect();
          return {ok:Math.abs(r.width-s.width)<1&&Math.abs(r.height-s.height)<1&&r.right<=s.left+.5&&
           parseFloat(getComputedStyle(b).borderInlineStartWidth)===1&&getComputedStyle(b).backgroundColor==='rgba(0, 0, 0, 0)',boxes:[r.toJSON(),s.toJSON()],style:[getComputedStyle(b).borderInlineStartWidth,getComputedStyle(b).backgroundColor]};
        }""")
        assert balance_geometry["ok"],(width,theme,balance_geometry)
        p.locator("#balance-exact-open").tap()
        expect(p.locator("#balance-exact-lines dd")).to_have_text(["$10.050","+$1.399,49","$11.449,49"])
        expect(p.locator("#home-balance-rounding")).to_be_visible()
        p.keyboard.press("Escape")
        expect(p.locator("#balance-exact-open")).to_be_focused()
        assert p.locator(".gross-rate-empty").count()==2
        rates=p.locator(".gross-rate-empty").evaluate_all("es=>es.map(e=>e.getBoundingClientRect().top)")
        assert abs(rates[0]-rates[1])<=1,rates
        p.evaluate("()=>{S.k={'2026-12-12':{km:20,h:2}};all()}")
        expect(p.locator(".gross-rate")).to_have_count(2)
        expect(p.locator(".gross-rate-empty")).to_have_count(0)
        p.evaluate("scrollTo({top:115,behavior:'instant'})")
        previous=p.evaluate("scrollY")
        assert previous>0
        nav.locator("[data-t=res]").tap()
        expect(nav.locator("[aria-current=page]")).to_have_attribute("data-t","res")
        nav.locator("[data-t=ini]").tap()
        p.wait_for_function("(previous)=>Math.abs(scrollY-previous)<2",arg=previous)
        nav.locator("[data-t=ini]").tap()
        p.wait_for_function("scrollY===0")
        p.evaluate("""()=>{
          const e=document.querySelector('#wishlist-open');
          const top=document.querySelector('nav').getBoundingClientRect().top;
          scrollTo({top:Math.max(0,e.getBoundingClientRect().top-top+25),behavior:'instant'});
          e.focus({preventScroll:true});
        }""")
        p.wait_for_function("""()=>{const e=document.activeElement;
          return e.id==='wishlist-open'&&e.getBoundingClientRect().bottom<=document.querySelector('nav').getBoundingClientRect().top-5;
        }""")
        p.evaluate("scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
        assert p.locator("#ruta-open-agenda").evaluate("e=>e.getBoundingClientRect().bottom < document.querySelector('nav').getBoundingClientRect().top")
        nav.locator("[data-t=bud]").tap()
        p.locator("#personal-categories > summary").tap()
        p.evaluate("scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
        assert p.locator("#saveB").evaluate("e=>e.getBoundingClientRect().bottom < document.querySelector('nav').getBoundingClientRect().top")
    assert not errors,errors
    print(f"PASS {width}×{height} {theme}: dock, all five tabs and account-free navigation",flush=True)
    p.close()
 b.close()
