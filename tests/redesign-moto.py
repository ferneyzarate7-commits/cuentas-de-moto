"""Approved Mi moto sheet with synthetic data only and no cloud traffic."""
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1] / 'public'
host = 'moto-redesign.test'
shot = os.getenv('MOTO_REDESIGN_SHOTS')

def serve(route):
    req = urlsplit(route.request.url)
    path = root / (req.path.lstrip('/') or 'index.html')
    if req.netloc == host and path.parent == root and path.is_file():
        route.fulfill(path=path)
    else:
        route.abort()

with sync_playwright() as w:
    engine = os.environ.get('MOTO_ENGINE', 'webkit')
    browser = w.webkit.launch() if engine == 'webkit' else w.chromium.launch(executable_path=os.environ['CHROMIUM'])
    scenarios=[(320,'dark'),(390,'dark'),(430,'dark'),(390,'light')]
    if os.getenv('MOTO_TEST_NARROW')=='1':
        scenarios=scenarios[:1]
    for width, color in scenarios:
        p=browser.new_page(viewport={'width':width,'height':844},device_scale_factor=2,is_mobile=True,
           has_touch=True,color_scheme=color,timezone_id='America/Bogota')
        p.set_default_timeout(6500)
        p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
        p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});")
        p.route('**/*',serve)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto('http://'+host)
        p.evaluate("""()=>{
          S.mo={marca:'Suzuki',linea:'Gixxer FI ABS',anio:'2024',color:'Azul',placa:'ABC00X',cilindraje:155,
                combustible:'Gasolina',servicio:'Particular',vin:'IDENTIFICADOR-SINTÉTICO'};
          setOdometer(38000);
          S.m=[{id:11,c:'Aceite y filtro',f:'2026-11-20',km:37000,v:78000,int:2000}];
          S.vehiclePlanYear=2027;
          S.vehicleObligations=[{id:'demo1',name:'SOAT',date:'2027-01-26',amount:360000},
            {id:'demo2',name:'Tecnomecánica',date:'2027-01-26',amount:240000},
            {id:'demo3',name:'Impuesto vehicular',date:'2027-02-20',amount:180000}];
          all();window.preDesign=JSON.stringify(S);
        }""")
        panel=p.locator('#moto-panel')
        close=p.locator('#moto-close')
        open_button=p.locator('#moto-trigger')
        def bounded():
            assert panel.evaluate('(el)=>el.scrollWidth<=el.clientWidth+1'), (width,color,panel.evaluate('el=>[el.scrollWidth,el.clientWidth]'))
            assert close.evaluate('(el)=>el.getBoundingClientRect().height>=44')
        def capture(name):
            if shot and width==390 and color=='dark':
                p.screenshot(path=str(Path(shot)/f'moto-{name}.png'),animations='disabled')

        open_button.click()
        expect(close).to_be_focused()
        expect(p.locator('#moto-view-summary')).to_be_visible()
        expect(p.locator('#moto-summary-odometer')).to_contain_text('38.000')
        expect(p.locator('#moto-summary-service')).to_contain_text('1.000')
        due_rows=p.locator('#moto-summary-dates button')
        expect(due_rows).to_have_count(3)
        expect(due_rows.locator('strong')).to_have_text(['SOAT','Tecnomecánica','Impuesto vehicular'])
        assert due_rows.nth(0).locator('small').inner_text()==due_rows.nth(1).locator('small').inner_text()
        expect(p.locator('#moto-summary-reserve')).to_contain_text('$65.000')
        assert p.locator('#moto-hero-title').evaluate("(e)=>parseFloat(getComputedStyle(e).fontSize)") >= (25 if width>=390 else 24)
        assert panel.evaluate("(e)=>getComputedStyle(e).backgroundColor")==("rgb(12, 17, 27)" if color=="dark" else "rgb(244, 247, 252)")
        bounded();capture('resumen')

        obligations=p.locator('.moto-cta [data-moto-action=obligations]')
        obligations.click()
        expect(p.locator('#moto-view-obligations')).to_be_visible()
        expect(p.locator('#obl .vehicle-obligation')).to_have_count(3)
        expect(p.locator('#obl .vehicle-obligation').first).to_contain_text('$360.000')
        expect(p.locator('#vehicle-provision')).to_contain_text('$65.000')
        bounded();capture('obligaciones')
        p.locator('#moto-view-back').click()
        expect(p.locator('#moto-view-summary')).to_be_visible()
        expect(obligations).to_be_focused()

        p.locator('[data-moto-route=maintenance]').click()
        expect(p.locator('#moto-view-summary')).to_be_hidden()
        expect(p.locator('#moto-feature-history')).to_contain_text('$78.000')
        expect(p.locator('#moto-feature-service')).to_contain_text('39.000 km')
        bounded();capture('mantenimiento')
        p.get_by_role('button',name='Registrar mantenimiento',exact=True).click()
        expect(p.locator('#mcmp')).to_be_focused()
        expect(p.locator('#addM')).to_be_visible()
        p.get_by_text('Historial de mantenimiento',exact=True).click()
        expect(p.locator('#mhist')).to_contain_text('$78.000')
        p.get_by_text('Repuestos y precios',exact=True).click()
        expect(p.locator('#parts-list')).to_be_visible()

        p.locator('[data-moto-route=profile]').click()
        expect(p.locator('#vehicle-profile')).to_contain_text('ABC00X')
        expect(p.get_by_text('IDENTIFICADOR-SINTÉTICO',exact=True)).to_be_hidden()
        bounded();capture('ficha')
        p.locator('#vehicle-technical > summary').click()
        expect(p.get_by_text('IDENTIFICADOR-SINTÉTICO',exact=True)).to_be_visible()
        p.get_by_text('Consultas oficiales',exact=True).click()
        expect(p.locator('#official-links')).to_be_visible()
        p.get_by_text('Actualizar con formulario',exact=True).click()
        expect(p.locator('#vehicle-form-text')).to_be_visible()
        assert p.evaluate('JSON.stringify(S)===preDesign')

        p.keyboard.press('Escape')
        expect(panel).to_be_hidden()
        expect(open_button).to_be_focused()
        p.locator('#odometer-edit').click()
        expect(p.locator('#moto-view-profile')).to_be_visible()
        expect(p.locator('#mk')).to_be_focused()
        close.click()
        p.locator('#plan-vehicle').click()
        expect(p.locator('#moto-view-obligations')).to_be_visible()
        expect(p.locator('#ob-editor')).to_be_visible()
        close.click()

        p.evaluate("""()=>{
          S.vehicleObligations[0].date='2026-12-01';
          S.vehicleObligations[1].date='2026-12-01';
          S.vehicleObligations.push({id:'long',name:'Obligación con nombre excepcionalmente largo XYZXYZXYZXYZXYZXYZ',date:'',amount:1234567890});
          const soat=S.vehicleObligations[0];
          S.b.occurrenceMarks=[{...vehiclePaymentOccurrence(soat),paidAt:'2026-12-02'}];all();
        }""")
        open_button.click()
        bounded()
        expect(p.locator('#moto-view-summary')).to_be_visible()
        expect(due_rows).to_have_count(4)
        expect(due_rows.nth(0)).to_contain_text('Pagado')
        expect(due_rows.nth(1)).to_contain_text('Vencido')
        expect(due_rows.nth(3)).to_contain_text('Fecha por confirmar')
        due_rows.nth(2).click()
        expect(p.locator('#moto-view-obligations')).to_be_visible()
        bounded()
        close.click()
        p.evaluate("""()=>{
          delete S.vehicleObligations; delete S.vehiclePlanYear; delete S.vehiclePlan2027;
          delete S.p27; S.ob={soat:0,tec:0,imp:0,seg:0};
          S.doc={SOAT:'2027-01-26'};all();
        }""")
        open_button.click()
        expect(due_rows).to_have_count(1)
        expect(due_rows.first).to_contain_text('SOAT')
        assert not errors,errors
        p.close()
        print(engine, width, color, ': datos reales de prueba, subpantallas, accesos, foco y ancho correctos')
    browser.close()
