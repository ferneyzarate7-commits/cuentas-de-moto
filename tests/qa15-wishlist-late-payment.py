"""Mobile WebKit: the Agenda and Lista secreta agree on blocking overdue obligations."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "public"
HOST = "lista-atrasos.test"
NOW = datetime(2026, 12, 9, 15, tzinfo=timezone.utc)
with sync_playwright() as w:
    browser = w.webkit.launch()
    for width, color in ((320, "dark"), (402, "dark")):
        page = browser.new_page(viewport={"width": width, "height": 874}, color_scheme=color,
                                is_mobile=True, has_touch=True, timezone_id="America/Bogota")
        page.clock.set_fixed_time(NOW)
        page.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def serve(route):
            u = urlsplit(route.request.url)
            f = ROOT / (u.path.lstrip("/") or "index.html")
            if u.hostname != HOST or not f.is_file() or f.parent != ROOT:
                return route.abort()
            if f.name == "supabase.js":
                return route.fulfill(body="window.MotoCloud={currentUser:async()=>null};",
                                     content_type="application/javascript")
            return route.fulfill(path=f)

        page.route("**/*", serve)
        page.goto("https://" + HOST)
        page.evaluate("""()=>{
          const month='2026-12', paidDate='2026-12-08';
          Object.assign(S,{g:[],d:[],k:{},x:{},vehicleObligations:[],openingBalances:{[month]:300000},
            wallets:[{name:'Nequi',balance:300000}]});
          Object.assign(S.b,{cat:{Internet:45000},payDays:{Internet:15},cycles:{},monthlyCat:{},e:[],
            monthlyDueFrom:'2026-11',monthlyDueHistory:{
              '2026-11':{closed:true,dues:{Internet:{date:'2026-11-15',amount:45000}},cycles:{}}},
            paidOutside:[{name:'Internet',month,date:'2026-12-15',paidAt:paidDate,amount:45000,budgetFixed:true}],
            occurrenceMarks:[]});
          S.wishlist={items:[{id:'meta-perfume',name:'Perfume',price:90000,saved:0,priority:2}],cushion:0,
            liquid:['nequi'],checked:{date:'2026-12-09',signature:JSON.stringify([['nequi',300000]])}};
          all();
        }""")
        caption = page.locator("#wishlist-caption")
        free = page.locator("#wishlist-free")
        buy = page.locator("#wishlist-items [data-wish=buy]")
        expect(caption).to_have_text("Pagos por cubrir")
        page.locator("#wishlist-open").tap()
        expect(free).to_have_text("—")
        expect(buy).to_be_disabled()
        expect(page.locator("#wishlist-funds-note")).to_contain_text("pendientes o vencidos")
        page.locator("#wishlist-close").tap()
        page.locator("#ruta-open-agenda").tap()
        page.locator('#next-payment [data-payment-panel="due-overdue"] > summary').tap()
        outstanding = page.locator('#next-payment input[data-name="Internet"][data-date="2026-11-15"]')
        expect(outstanding).to_be_visible()
        expect(outstanding).to_have_attribute("data-amount", "45000")
        # Pay externally without recording a second debit.
        page.once("dialog", lambda dialog: dialog.dismiss())
        outstanding.tap()
        expect(outstanding).to_have_count(0)
        page.keyboard.press("Escape")
        expect(caption).to_have_text("$300.000 de plata libre")
        page.locator("#wishlist-open").tap()
        expect(free).to_have_text("$300.000")
        expect(buy).to_be_enabled()
        # A future payment of this month still blocks; January did not.
        # Include a matching scheduled expense to ensure the explanation is singular.
        page.evaluate("""()=>{S.b.paidOutside=S.b.paidOutside.filter(p=>p.month!=='2026-12');
          S.b.e=[{id:81,c:'Internet',f:'2026-12-15',v:45000,paymentState:'scheduled'}];all()}""")
        expect(free).to_have_text("—")
        expect(buy).to_be_disabled()
        page.locator("#wishlist-details > summary").tap()
        expect(page.locator("#wishlist-breakdown").get_by_text("Internet", exact=True)).to_have_count(1)
        # Marking the recurring payment does not erase a separately unconfirmed expense.
        page.evaluate("""()=>{S.b.paidOutside.push({name:'Internet',month:'2026-12',date:'2026-12-15',
          paidAt:'2026-12-08',amount:45000,budgetFixed:true});all()}""")
        expect(free).to_have_text("—")
        # A current vehicle obligation is also sourced from Agenda and blocks.
        page.evaluate("""()=>{S.b.e=[];S.vehicleObligations=[{
          id:'soat-test',name:'SOAT',date:'2026-12-22',amount:370000}];all()}""")
        expect(free).to_have_text("—")
        expect(page.locator("#wishlist-breakdown").get_by_text("SOAT", exact=True)).to_have_count(1)
        assert not errors, errors
        page.close()
        print(f"PASS: WebKit {width}px {color} deuda de mes previo, agenda, saldo y débito pendiente.")
    browser.close()
