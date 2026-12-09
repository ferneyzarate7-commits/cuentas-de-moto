(() => {
  "use strict";
  const stat=(title,value)=>'<span class="fixed-metric"><span>'+title+'</span><strong>'+value+'</strong></span>';
  const status=$("fixed-status"), stats=$("fixed-metrics"), info=$("fixed-breakdown");
  const monthField=$("fixed-calendar-month"),yearField=$("fixed-calendar-year"), prev=$("fixed-prev-month"),next=$("fixed-next-month");
  const grid=$("fixed-calendar-grid"), daysBody=$("fixed-calendar-days"), calendar=$("fixed-calendar");
  const detail=$("fixed-calendar-detail"), todayButton=$("fixed-calendar-today");
  const holidayList=document.createElement("ul");
  holidayList.id="fixed-calendar-holiday-list";
  holidayList.setAttribute("aria-label","Festivos del mes");
  detail.before(holidayList);
  let shown=0,currentDay="",yearsFrom=0,calendarKey="";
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
    const first=monthIndex(currentYear,0),last=monthIndex(currentYear+30,11);
    if(shown<first||shown>last)shown=indexOf(currentDay);
    const key=shown+":"+currentDay;
    if(calendarKey===key)return;
    calendarKey=key;
    if(yearsFrom!==currentYear){
      yearField.replaceChildren(...Array.from({length:31},(_,i)=>new Option(String(currentYear+i),String(currentYear+i))));
      yearsFrom=currentYear;
    }
    const year=Math.floor(shown/12),i=shown%12;
    yearField.value=String(year);monthField.value=String(i);
    prev.disabled=shown===first;next.disabled=shown===last;
    todayButton.hidden=shown===indexOf(currentDay);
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
    function showHoliday(day){
      const holiday=holidays.get(day);
      if(!holiday)return;
      for(const cell of daysBody.querySelectorAll("button"))
        cell.setAttribute("aria-pressed",String(cell.closest("td").dataset.day===day));
      for(const control of holidayList.querySelectorAll("button"))
        control.setAttribute("aria-pressed",String(control.dataset.holiday===day));
      detail.textContent=day.slice(8)+"/"+day.slice(5,7)+" · "+holiday.name+(holiday.weekday?"":" (fin de semana)");
    }
    for(const button of daysBody.querySelectorAll("button"))
      button.onclick=()=>showHoliday(button.closest("td").dataset.day);
    for(const button of holidayList.querySelectorAll("button"))
      button.onclick=()=>showHoliday(button.dataset.holiday);
  }
  function chooseMonth(value){shown=value;renderCalendar();}
  calendar.addEventListener("toggle",renderCalendar);
  prev.onclick=()=>chooseMonth(shown-1);
  next.onclick=()=>chooseMonth(shown+1);
  const onSelect=()=>chooseMonth(monthIndex(Number(yearField.value),Number(monthField.value)));
  yearField.onchange=monthField.onchange=onSelect;
  todayButton.onclick=()=>{chooseMonth(indexOf(currentDay));monthField.focus();};
  function render(today, totals, todayTotals){
    const cutoff=iso(today),month=cutoff.slice(0,7);
    if(!currentDay||shown===indexOf(currentDay))shown=indexOf(cutoff);
    currentDay=cutoff;
    renderCalendar();
    const monthly=monthPlan(month);
    const net=netForBudget(totals);
    const pace=MotoFixedGoal.pace(month,cutoff,monthly,net);
    const showToday=monthly>0 && MotoFixedGoal.isBusinessDay(cutoff);
    const projection=showToday?MotoFixedGoal.generateToday(cutoff,pace.target,totals,todayTotals,S.s,
      MotoFixedGoal.typicalBusinessKm(cutoff,S.k,S.d)):null;
    const pending=projection?.amount;
    const surplus=projection?.surplus||0;
    const delta=projection?(pending===null?null:surplus-pending):pace.delta;
    status.textContent=!monthly?"Sin presupuesto para este mes":
      delta===null?"Por generar hoy: —":
      delta>0?"Adelantado "+cop(delta):
      delta<0?(projection?"Por generar hoy: "+cop(-delta):"Faltan "+cop(-delta)+" para ir al día"):
      pace.elapsed?"Vas al día":"Aún no hay días hábiles";
    status.dataset.pace=monthly && delta!==null?(delta<0?"behind":delta>0?"ahead":""):"";
    stats.innerHTML=stat("Neto para presupuesto",cop(pace.actual))+stat("Meta a hoy",monthly?cop(pace.target):"—");
    $("fixed-days").textContent=pace.elapsed+" de "+pace.days+" días hábiles";
    info.innerHTML=(monthly?
      row("Presupuesto total del mes",cop(monthly))+row("Meta neta por día",cop(monthly/pace.days))+
      row("Falta para cubrir el presupuesto",cop(pace.remaining)):
      '<p>Agrega los montos de tus categorías en Presupuesto para ver la meta.</p>')+
      (!projection?"":projection.missingFuelRate?'<p>Configura el rendimiento de la moto para estimar la gasolina.</p>':
        projection.missingKm?'<p>Registra kilómetros de una jornada para estimar los costos de hoy.</p>':
        '<div class="fixed-formula">'+row("Gasolina y mantenimiento de hoy",cop(projection.costs))+
        '</div><p>'+(projection.covered?"Sin estimación adicional: ya registraste el gasto de hoy.":"Incluye lo registrado y la estimación pendiente de hoy.")+'</p>')+
      '<div class="fixed-formula">'+row("Ingreso bruto",cop(totals.ing))+row("Comisiones",cop(totals.com))+
      row("Gasolina y mantenimiento del mes",cop(totals.comb+totals.mant))+'</div>'+
      '<p>El neto se compara con todo el presupuesto, antes de restar gastos personales.</p>'+
      '<p>Si trabajas un festivo o fin de semana, el neto suma y la meta no avanza.</p>';
  }
  window.MotoFixedGoalView=Object.freeze({render});
  const now=new Date(),day=iso(now);
  render(now,calc([day.slice(0,7)+"-01",day,1]),calc([day,day,1]));
})();
