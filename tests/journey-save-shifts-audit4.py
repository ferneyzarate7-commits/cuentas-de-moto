"""Regression coverage for retrying failed journeys and overnight schedules."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

base=Path(__file__).resolve().parents[1]/'public'
host='moto-audit4-journey.test'
with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='America/Bogota')
    p.clock.set_fixed_time(datetime(2026,12,6,16,tzinfo=timezone.utc))
    p.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true})")
    def route(r):
        u=urlsplit(r.request.url)
        f=base/(u.path[1:] or 'index.html')
        return r.fulfill(path=f) if u.netloc==host and f.parent==base and f.is_file() else r.abort()
    p.route('**/*',route)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://'+host)
    p.evaluate("""() => {
      setOdometer(35000);
      save({requireLocal:true});resetUndoBaseline();
      S.s.galon=16000;
      save({requireLocal:true});all();loadDay();
    }""")
    initial=p.evaluate("() => [JSON.stringify(S),journeyFormBaseline,lastSavedSnapshot,undoSnapshot,undoExpiresAt,dirty]")
    assert initial[3]
    def state():
        return p.evaluate("() => [JSON.stringify(S),journeyFormBaseline,lastSavedSnapshot,undoSnapshot,undoExpiresAt,dirty]")
    date=p.locator('#f').input_value()
    assert date=='2026-12-06'
    p.locator('nav [data-t=reg]').tap()
    p.locator('#i_Didi').fill('120000')
    p.locator('#km').fill('50')
    button=p.locator('#addD')
    status=p.locator('#journey-storage-error')
    within=p.locator('#shift-options')
    expect(within).to_be_hidden()
    p.locator('#shift-toggle').tap()
    p.locator('#shift-mode').check()
    p.locator('#shift-second').check()
    overnight=p.locator('#shift-next-day')
    def set_shifts(a,b,c,d):
        for selector,value in zip(('#shift-start-1','#shift-end-1','#shift-start-2','#shift-end-2'),(a,b,c,d)):
            p.locator(selector).fill(value)
    set_shifts('18:00','20:00','00:00','02:00')
    expect(p.locator('#h')).to_have_value('')
    overnight.check()
    expect(p.locator('#h')).to_have_value('4')
    expect(p.locator('#shift-total')).to_contain_text('4 h 0 min')
    assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
    # Explicit rollover, untouched legacy auto-rollover, exact 24 hours, and invalid spans.
    assert p.evaluate("""() => [
      shiftMinutes([['18:00','20:00'],['00:00','02:00']],true),
      shiftMinutes([['18:00','20:00'],['00:00','02:00']],false),
      shiftMinutes([['18:00','01:00'],['01:00','04:00']],false),
      shiftMinutes([['18:00','01:00'],['00:00','04:00']],true),
      shiftMinutes([['18:00','20:00'],['16:00','18:00']],true),
      shiftMinutes([['18:00','20:00'],['16:00','18:01']],true),
      shiftMinutes([['18:00','20:00'],['19:00','21:00']],false)
    ]""")==[4*60,None,10*60,None,4*60,None,None]
    p.locator('#shift-toggle').tap()
    expect(within).to_be_hidden()
    p.evaluate("""()=>{window.setItemBackup=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};}""")
    for _ in range(2):
        button.tap()
        expect(status).to_be_visible()
        expect(button).to_have_text('Reintentar guardado')
        expect(button).to_have_attribute('aria-describedby','journey-storage-error')
        expect(p.locator('#journey-edit-date')).to_be_hidden()
        expect(p.locator('#i_Didi')).to_have_value('$120.000')
        expect(p.locator('#km')).to_have_value('50')
        expect(p.locator('#h')).to_have_value('4')
        assert p.evaluate('odometerValue()')==35000
        assert state()==initial
    p.evaluate('()=>{Storage.prototype.setItem=window.setItemBackup}')
    button.tap()
    expect(status).to_be_hidden()
    expect(button).to_have_text('Actualizar jornada')
    expect(p.locator('#journey-edit-date')).to_be_visible()
    assert p.evaluate("() => [S.d.length,S.d[0].ing,S.k[$('f').value].h,odometerValue()]")==[1,120000,4,35050]
    p.reload()
    assert p.evaluate("() => [S.d.length,S.k[$('f').value].shiftNextDay,odometerValue()]")==[1,True,35050]
    p.locator('nav [data-t=reg]').tap()
    expect(within).to_be_hidden()
    expect(p.locator('#h')).to_have_value('4')
    p.locator('#shift-toggle').tap()
    expect(overnight).to_be_checked()
    p.locator('#shift-end-2').fill('03:00')
    p.evaluate("()=>{window.setItemBackup=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('test','QuotaExceededError')};}")
    button.tap()
    expect(status).to_be_visible()
    expect(p.locator('#shift-end-2')).to_have_value('03:00')
    expect(p.locator('#journey-edit-date')).to_be_visible()
    assert p.evaluate("() => [S.d.length,S.k[$('f').value].h,odometerValue()]")==[1,4,35050]
    p.evaluate('()=>{Storage.prototype.setItem=window.setItemBackup}')
    button.tap()
    assert p.evaluate("() => [S.d.length,S.k[$('f').value].h,odometerValue()]")==[1,5,35050]
    p.evaluate("""() => {
        S.k[$("f").value]={km:50,h:10,shifts:[['18:00','01:00'],['01:00','04:00']]};
        loadDay();
    }""")
    expect(within).to_be_hidden()
    expect(p.locator('#h')).to_have_value('10')
    p.locator('#shift-toggle').tap()
    expect(overnight).not_to_be_checked()
    assert not errors,errors
    print('PASS: single journal save after repeated quota failures, full state/undo rollback, old and explicit overnight shifts, 24h and overlap validation')
    b.close()
