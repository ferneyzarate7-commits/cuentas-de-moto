"""Exercising the actual Mi moto > Ficha paste flow with only synthetic data."""
from datetime import datetime, timezone
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1] / "public"
host = "vehicle-form-redesign.test"
engine = os.getenv("MOTO_ENGINE", "webkit")
width = int(os.getenv("MOTO_WIDTH", "390"))

with sync_playwright() as w:
    b = w.webkit.launch() if engine == "webkit" else w.chromium.launch(executable_path=os.environ["CHROMIUM"])
    p = b.new_page(viewport={"width":width,"height":844}, color_scheme="dark", timezone_id="America/Bogota", is_mobile=True, has_touch=True)
    p.set_default_timeout(12000)
    p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
    def route(request):
        url=urlsplit(request.request.url)
        file=root/(url.path[1:] or "index.html")
        return request.fulfill(path=file) if url.netloc==host and file.parent==root and file.is_file() else request.abort()
    p.route("**/*",route)
    errors=[]
    p.on("pageerror",lambda error:errors.append(str(error)))
    p.goto("http://"+host)
    p.evaluate("""()=>{
      S.mo={marca:'Demo',linea:'Prueba 155',placa:'ABC12D',km:38000,vin:'VIN-SINTETICO-2'};
      S.odo={value:38000,date:'2026-12-06',km:0};
      S.vehiclePlanYear=2027;
      S.vehicleObligations=[{id:'demo-1',name:'SOAT',date:'2027-01-26',amount:370000},
      {id:'demo-2',name:'Tecnomecánica',date:'2027-01-26',amount:240000},
      {id:'demo-3',name:'Impuesto vehicular',date:'2027-02-20',amount:200000}];
      all(); save({requireLocal:true});
    }""")
    p.locator("#moto-trigger").click()
    p.locator("[data-moto-route=profile]").click()
    p.get_by_text("Actualizar con formulario",exact=True).click()
    p.locator("#vehicle-prompt").click()
    prompt=p.locator("#vehicle-prompt-text").input_value()
    assert "DATOS DE LA MOTO" in prompt and "OBLIGACIONES VEHICULARES 2027" in prompt
    assert "* SOAT —" in prompt and "* Tecnomecánica —" in prompt and "* Impuesto vehicular —" in prompt
    assert "* Seguro voluntario —" not in prompt and "VIN-SINTETICO-2" not in prompt
    form=p.locator("#vehicle-form-text")
    expect(form).to_be_visible()
    good="""DATOS DE LA MOTO
* Placa — ABC12D
* Marca y línea — Demo · Prueba 155 Actualizada
* Modelo y color — 2024 · Azul
* Kilometraje actual — 38.500 km

OBLIGACIONES VEHICULARES 2027
* SOAT — Vence el 26/01/2027. Valor proyectado $390.000. [Fuente](https://example.com/soat)
* Tecnomecánica — Vence el 26/01/2027. Valor proyectado $250.000.
* Impuesto vehicular — Vence el 20/02/2027. Reserva proyectada $220.000.
"""
    snap=p.evaluate("JSON.stringify(S)")
    form.evaluate("""(el,value)=>{
      const event = new Event('paste', {cancelable:true,bubbles:true});
      Object.defineProperty(event,'clipboardData',{value:{getData:()=>value}});
      el.dispatchEvent(event);
    }""",good)
    expect(form).to_have_value(good)
    expect(p.locator("#vehicle-form-status")).to_contain_text("Formulario pegado")
    assert p.evaluate("JSON.stringify(S)")==snap
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("actualizadas")
    assert p.evaluate("[S.mo.linea,odometerValue(),S.vehicleObligations.map(x=>[x.id,x.amount])]")==[
        "Prueba 155 Actualizada",38500,[["demo-1",390000],["demo-2",250000],["demo-3",220000]]]
    form.fill(good.replace("ABC12D","DEF34G"))
    snap=p.evaluate("JSON.stringify(S)")
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-review")).to_be_visible()
    expect(p.locator("#vehicle-form-preview")).to_contain_text("DEF34G")
    assert p.evaluate("JSON.stringify(S)")==snap
    p.locator("#cancel-vehicle-form").click()
    expect(p.locator("#vehicle-form-review")).to_be_hidden()
    assert p.evaluate("JSON.stringify(S)")==snap
    form.fill(good.replace("$390.000","$390.010,60"))
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("Revisa el valor en pesos de SOAT")
    assert p.evaluate("JSON.stringify(S)")==snap
    form.fill(good.replace("$390.000","$400.000"))
    p.evaluate("""()=>{window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw Error('Prueba sin almacenamiento')};}""")
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("No se pudo guardar")
    assert p.evaluate("JSON.stringify(S)")==snap
    expect(form).to_have_value(good.replace("$390.000","$400.000"))
    p.evaluate("()=>{Storage.prototype.setItem=window.realSet;}")
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("actualizadas")
    assert p.evaluate("S.vehicleObligations[0].amount")==400000
    for broken in ("$22.40","$390.000,00"):
        original=p.evaluate("JSON.stringify(S)")
        form.fill(good.replace("$390.000",broken))
        p.locator("#apply-vehicle-form").click()
        expect(p.locator("#vehicle-form-status")).to_contain_text("Revisa el valor en pesos de SOAT")
        assert p.evaluate("JSON.stringify(S)")==original
    form.fill(good.replace("38.500 km","37.000 km"))
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("Conservamos la lectura mayor")
    assert p.evaluate("odometerValue()")==38500
    p.evaluate("""()=>{
      S.b.occurrenceMarks=[{kind:'vehicle',name:'SOAT',plate:'ABC12D',date:'2027-01-26',id:'demo-1',paidAt:'2026-12-06'}];
      S.vehicleInsurance={SOAT:'Póliza sintética vieja'};
    }""")
    form.fill(good.replace("ABC12D","DEF34G").replace("38.500 km","1.250 km"))
    p.locator("#apply-vehicle-form").click()
    expect(p.locator("#vehicle-form-review")).to_be_visible()
    p.locator("#replace-vehicle-form").click()
    expect(p.locator("#vehicle-form-status")).to_contain_text("actualizadas")
    assert p.evaluate("[S.mo.placa,odometerValue(),S.vehicleDocumentPlate,S.vehicleInsurance.SOAT ?? null,S.b.occurrenceMarks[0].plate,occurrenceMark(vehiclePaymentOccurrence(S.vehicleObligations[0]))??null]")==[
        "DEF34G",1250,"ABC12D",None,"ABC12D",None]
    assert not errors,errors
    print(f"{engine} {width}px: prompt con tres obligaciones; pegar sin guardar; mismo vehículo; reemplazo con revisión/cancelar; entrada inválida; recuperación de fallo de almacenamiento.")
    b.close()
