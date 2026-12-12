(() => {
  "use strict";
  const stat=(title,value)=>'<span class="fixed-metric"><span>'+title+'</span><strong>'+value+'</strong></span>';
  const paceText=$("fixed-pace-text");
  const status=$("fixed-status"), stats=$("fixed-metrics"), monthLeft=$("fixed-month-left"), info=$("fixed-breakdown");
  const monthField=$("fixed-calendar-month"),yearField=$("fixed-calendar-year"), prev=$("fixed-prev-month"),next=$("fixed-next-month");
  const grid=$("fixed-calendar-grid"), daysBody=$("fixed-calendar-days"), calendar=$("fixed-calendar");
  const detail=$("fixed-calendar-detail"), todayButton=$("fixed-calendar-today");
  const holidayList=document.createElement("ul");
  holidayList.id="fixed-calendar-holiday-list";
  holidayList.setAttribute("aria-label","Festivos del mes");
  detail.before(holidayList);
  let shown=0,currentDay="",yearsFrom=0,calendarKey="",selectedHoliday="";
  const monthLabel=new Intl.DateTimeFormat("es-CO",{month:"long",timeZone:"UTC"});
  const dateLabel=new Intl.DateTimeFormat("es-CO",{weekday:"long",day:"numeric",month:"long",timeZone:"UTC"});
  const titleCase=text=>text[0].toLocaleUpperCase("es-CO")+text.slice(1);
  const monthIndex=(year,i)=>year*12+i;
  const indexOf=day=>monthIndex(Number(day.slice(0,4)),Number(day.slice(5,7))-1);
  const dateOf=day=>new Date(day+"T12:00:00Z");
  const idleDetail="Toca un festivo para ver su nombre.";
  monthField.replaceChildren(...Array.from({length:12},(_,i)=>new Option(titleCase(monthLabel.format(new Date(Date.UTC(2026,i,1)))),String(i))));
  function renderCalendar(){
    if(!calendar.open||!currentDay)return;
    const currentYear=Number(currentDay.slice(0,4));
    const first=monthIndex(currentYear-1,0),last=monthIndex(currentYear+30,11);
    if(shown<first||shown>last)shown=indexOf(currentDay);
    const key=shown+":"+currentDay;
    if(calendarKey===key)return;
    calendarKey=key;
    if(yearsFrom!==currentYear){
      yearField.replaceChildren(...Array.from({length:32},(_,i)=>new Option(String(currentYear-1+i),String(currentYear-1+i))));
      yearsFrom=currentYear;
    }
    const year=Math.floor(shown/12),i=shown%12;
    yearField.value=String(year);monthField.value=String(i);
    prev.disabled=shown===first;next.disabled=shown===last;
    todayButton.hidden=shown===indexOf(currentDay)&&!selectedHoliday;
    const item=MotoFixedGoal.annual(year)[i];
    const firstDate=dateOf(item.month+"-01"), offset=(firstDate.getUTCDay()+6)%7;
    const length=new Date(Date.UTC(year,i+1,0)).getUTCDate();
    const holidays=new Map(item.dates.map(h=>[h.day,h]));
    $("fixed-calendar-count").textContent=item.days+" días hábiles";
    grid.setAttribute("aria-label",titleCase(monthLabel.format(firstDate))+" de "+year);
    const rows=[];
    for(let n=0;n<Math.ceil((offset+length)/7)*7;n++){
      const index=n-offset+1;
      if(n%7===0)rows.push("<tr>");
      if(index<1||index>length)rows.push('<td class="cal-empty"></td>');
      else{
        const day=item.month+"-"+String(index).padStart(2,"0"), weekend=n%7>=5, holiday=holidays.get(day);
        const classes=[weekend?"cal-weekend":"",day===currentDay?"cal-today":"",holiday?"cal-holiday":""].filter(Boolean).join(" ");
        const dateName=titleCase(dateLabel.format(dateOf(day)));
        const current=day===currentDay?' aria-current="date"':"";
        rows.push('<td class="'+classes+'" data-day="'+day+'">'+(holiday?
          '<button class="cal-date" type="button"'+current+' aria-label="'+esc(dateName+", festivo: "+holiday.name)+'" aria-pressed="false">'+index+'</button>':
          '<time class="cal-date" datetime="'+day+'"'+current+' aria-label="'+dateName+'">'+index+'</time>')+'</td>');
      }
      if(n%7===6)rows.push("</tr>");
    }
    daysBody.innerHTML=rows.join("");
    detail.textContent=holidays.size?idleDetail:"Este mes no tiene festivos nacionales.";
    holidayList.hidden=!holidays.size;
    holidayList.replaceChildren(...Array.from(holidays,([day,holiday])=>{
      const li=document.createElement("li"),button=document.createElement("button");
      button.className="sec";
      button.type="button";
      button.dataset.holiday=day;
      button.setAttribute("aria-pressed","false");
      button.textContent=day.slice(8)+"/"+day.slice(5,7)+" · "+holiday.name;
      li.append(button);
      return li;
    }));
    function showHoliday(day,toggle=true){
      selectedHoliday=(toggle&&day===selectedHoliday)||!holidays.has(day)?"":day;
      const holiday=holidays.get(selectedHoliday);
      todayButton.hidden=shown===indexOf(currentDay)&&!selectedHoliday;
      for(const cell of daysBody.querySelectorAll("button"))
        cell.setAttribute("aria-pressed",String(cell.closest("td").dataset.day===selectedHoliday));
      for(const control of holidayList.querySelectorAll("button"))
        control.setAttribute("aria-pressed",String(control.dataset.holiday===selectedHoliday));
      detail.textContent=holiday?selectedHoliday.slice(8)+"/"+selectedHoliday.slice(5,7)+" · "+holiday.name+(holiday.weekday?"":" (fin de semana)"):
        holidays.size?idleDetail:"Este mes no tiene festivos nacionales.";
    }
    if(selectedHoliday)showHoliday(selectedHoliday,false);
    for(const button of daysBody.querySelectorAll("button"))
      button.onclick=()=>showHoliday(button.closest("td").dataset.day);
    for(const button of holidayList.querySelectorAll("button"))
      button.onclick=()=>showHoliday(button.dataset.holiday);
  }
  function chooseMonth(value){if(value!==shown)selectedHoliday="";shown=value;renderCalendar();}
  calendar.addEventListener("toggle",renderCalendar);
  prev.onclick=()=>chooseMonth(shown-1);
  next.onclick=()=>chooseMonth(shown+1);
  const onSelect=()=>chooseMonth(monthIndex(Number(yearField.value),Number(monthField.value)));
  yearField.onchange=monthField.onchange=onSelect;
  todayButton.onclick=()=>{
    selectedHoliday="";
    calendarKey="";
    chooseMonth(indexOf(currentDay));
    monthField.focus({preventScroll:true});
  };
  function render(today, totals, todayTotals){
    const cutoff=iso(today),month=cutoff.slice(0,7);
    if(!currentDay||shown===indexOf(currentDay)){if(indexOf(cutoff)!==shown)selectedHoliday="";shown=indexOf(cutoff);}
    currentDay=cutoff;
    renderCalendar();
    const monthly=monthPlan(month);
    const net=netForBudget(totals);
    const pace=MotoFixedGoal.pace(month,cutoff,monthly,net,roundJourneyCost(monthly/MotoFixedGoal.calendar(month).days));
    const showToday=monthly>0 && MotoFixedGoal.isBusinessDay(cutoff);
    const projection=showToday?MotoFixedGoal.generateToday(cutoff,pace.target,totals,todayTotals,S.s,
      MotoFixedGoal.typicalBusinessKm(cutoff,S.k,S.d),roundJourneyCost):null;
    const pending=projection?.amount;
    const delta=projection?(pending===null?null:projection.surplus-pending):pace.delta;
    // Keep the displayed comparison consistent with the gap, even on days
    // when the existing projection replaces recorded-mode costs for today.
    const compareNet=projection && delta!==null?pace.target+delta:pace.actual;
    const usesAdjustment=compareNet!==pace.actual;
    const state=delta===null?"Cálculo pendiente":delta>0?"Adelantado":delta<0?"Por debajo de la meta a hoy":"Al día";
    const tone=delta>0?"ahead":delta<0?"behind":"";
    const signed=value=>value===null?"—":(value>0?"+":value<0?"−":"")+cop(Math.abs(value));
    const monthlyGap=monthly?approximateHomeCost(pace.remaining):"";
    const displayedNet=approximateHomeCash(compareNet), displayedTarget=approximateHomeCost(pace.target);
    status.textContent=monthly?signed(delta):"Sin presupuesto para este mes";
    status.dataset.pace=monthly?tone:"";
    status.dataset.caption=monthly?(delta===null?"Cálculo pendiente":delta>0?"adelantado":delta<0?"por debajo":"al día"):"";
    status.setAttribute("aria-label",monthly?state+(delta===null?"":": "+signed(delta)):status.textContent);
    stats.hidden=!monthly;monthLeft.hidden=!monthly;
    stats.innerHTML=monthly?stat(usesAdjustment?"Neto con ajuste":"Neto acumulado",displayedNet)+stat("Meta a hoy",displayedTarget):"";
    monthLeft.innerHTML=monthly?'<span>Falta este mes</span><b>'+monthlyGap+'</b>':"";
    // Same exact figures as the comparison; never divide by a zero goal
    // or imply progress when today's cost projection is pending.
    const percent=monthly && delta!==null && pace.target>0
      ? Math.max(0,Math.round(100*compareNet/pace.target)) : null;
    paceText.hidden=percent===null || !Number.isFinite(percent);
    paceText.textContent=paceText.hidden?"":percent.toLocaleString("es-CO")+" % de la meta de hoy";
    const daysText=pace.elapsed+" de "+pace.days+" días hábiles";
    const compactDays=$("fixed-days-mini");
    compactDays.hidden=!monthly;
    compactDays.textContent=monthly?pace.elapsed+"/"+pace.days+" días hábiles":"";
    const days='<small id="fixed-days">'+daysText+"</small>";
    const pct=(value,max)=>Math.min(100,Math.max(0,max>0?100*value/max:0));
    const bar=(fill,style,mark=null)=>'<span class="fixed-bar '+style+'" aria-hidden="true">'+
      '<i style="width:'+fill+'%"></i>'+(mark===null?"":'<i class="fixed-bar-mark" style="left:'+mark+'%"></i>')+'</span>';
    const section=(title,right,html)=>'<section class="fixed-section"><h3><span>'+title+
      '</span>'+right+'</h3>'+html+'</section>';
    const scale=Math.max(pace.target*1.1,compareNet*1.02,1);
    const explainToday=!projection?"":projection.missingFuelRate?
      '<p>Configura el rendimiento para calcular el estimado de hoy.</p>':projection.missingKm?
      '<p>Registra kilómetros para calcular el estimado de hoy.</p>':
      projection.covered?'<p>El gasto de moto registrado hoy ya está incluido en el cálculo del ritmo. No se suma otro estimado.</p>':
      '<p>El ritmo de hoy incluye '+cop(projection.costs)+' de gasolina y mantenimiento, entre lo registrado y lo estimado.</p>';
    info.innerHTML=monthly?
      section("Ritmo a hoy",'<b class="fixed-delta" data-pace="'+tone+'">'+signed(delta)+'</b>',
        bar(pct(delta===null?0:compareNet,scale),tone,pct(pace.target,scale))+
        row(usesAdjustment?"Neto con ajuste de hoy":"Ya generaste, neto",displayedNet)+
        row("Debías llevar a hoy",displayedTarget)+days+explainToday)+
      section("Avance del mes",'<b>'+Math.round(pct(pace.actual,monthly))+'%</b>',
        bar(pct(pace.actual,monthly),"month")+row("Presupuesto del mes",cop(monthly))+
        row("Te falta generar en el mes",monthlyGap))+
      section("Cómo salió el neto","",
        row("Ingresos del mes",cop(totals.ing))+row("Comisiones","−"+cop(totals.com))+
        row("Gasolina y mantenimiento","−"+cop(totals.comb+totals.mant))+
        (usesAdjustment?row("Neto acumulado del mes",cop(pace.actual)):"")):
      '<p>Agrega los montos de tus categorías en Presupuesto para ver la meta.</p>'+days;
  }
  window.MotoFixedGoalView=Object.freeze({render});
  const now=motoCivilDate(),day=iso(now);
  render(now,calc([day.slice(0,7)+"-01",day,1]),calc([day,day,1]));
})();
