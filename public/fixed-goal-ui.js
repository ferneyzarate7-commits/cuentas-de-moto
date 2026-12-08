(() => {
  "use strict";
  const stat=(title,value)=>'<span class="fixed-metric"><span>'+title+'</span><strong>'+value+'</strong></span>';
  const status=$("fixed-status"), stats=$("fixed-metrics"), info=$("fixed-breakdown");
  const yearForm=$("fixed-calendar-form"), yearField=$("fixed-calendar-year");
  const list=$("fixed-calendar-months"), calendar=$("fixed-calendar");
  let year=0,currentYear=0,baseDays=20,calendarKey="";
  const monthLabel=new Intl.DateTimeFormat("es-CO",{month:"long",timeZone:"UTC"});
  function renderCalendar(){
    yearField.min=String(currentYear);
    yearField.max=String(currentYear+30);
    if(yearField!==document.activeElement)yearField.value=String(year);
    $("fixed-prev-year").disabled=year<=currentYear;
    $("fixed-next-year").disabled=year>=currentYear+30;
    if(!calendar.open || calendarKey===year+":"+baseDays)return;
    calendarKey=year+":"+baseDays;
    const openMonths=new Set([...list.querySelectorAll("details[open]")].map(el=>el.dataset.month));
    const annual=MotoFixedGoal.annual(year,baseDays);
    $("fixed-calendar-note").textContent="Días hábiles: lunes a viernes, sin festivos. Para tu meta: hasta "+baseDays+
      " días base, según el mes, menos los festivos de lunes a viernes. Toca un mes para ver las fechas.";
    list.innerHTML=annual.map(m=>{
      const month=monthLabel.format(new Date(m.month+"-01T12:00:00Z")), number=m.month.slice(5);
      const detail=m.dates.length?'<ul>'+m.dates.map(h=>'<li><time datetime="'+h.day+'">'+h.day.slice(8)+'/'+number+'</time> · '+esc(h.name)+
        (h.weekday?"":" <small>(fin de semana)</small>")+'</li>').join("")+'</ul>':'<p>No hay festivos nacionales en este mes.</p>';
      return '<details class="fixed-calendar-month" data-month="'+number+'"'+(openMonths.has(number)?" open":"")+
        '><summary><span>'+month+'</span><strong aria-label="'+m.businessDays+' días hábiles">'+m.businessDays+
        '</strong><strong aria-label="'+m.days+' días para la meta">'+m.days+'</strong></summary>'+detail+'</details>';
    }).join("");
  }
  function chooseYear(next){
    if(!Number.isInteger(next)||next<currentYear||next>currentYear+30)return;
    year=next;yearField.value=String(year);renderCalendar();
  }
  calendar.addEventListener("toggle",renderCalendar);
  $("fixed-prev-year").onclick=()=>chooseYear(year-1);
  $("fixed-next-year").onclick=()=>chooseYear(year+1);
  yearForm.onsubmit=event=>{event.preventDefault();if(yearField.reportValidity())chooseYear(Number(yearField.value));};
  function render(today, totals){
    const cutoff=iso(today),month=cutoff.slice(0,7),base=S.s.dias||26;
    currentYear=Number(month.slice(0,4));baseDays=base;
    if(year<currentYear||year>currentYear+30)year=currentYear;
    renderCalendar();
    const plan=Object.keys(S.b.cat).filter(name=>categorySchedule(name,month).fixed)
      .map(name=>[name,categoryPlan(name,month)]).filter(([,n])=>n>0);
    const monthly=plan.reduce((sum,[,n])=>sum+n,0);
    const net=totals.ing-totals.com-totals.comb-totals.mant;
    const pace=MotoFixedGoal.pace(month,base,cutoff,monthly,net);
    status.textContent=!monthly?"Sin fijos en el presupuesto":pace.delta>0?"Adelantado "+cop(pace.delta):
      pace.delta<0?"Faltan "+cop(-pace.delta)+" para ir al día":pace.elapsed?"Vas al día":"Aún no hay días hábiles";
    status.dataset.pace=monthly?(pace.delta<0?"behind":pace.delta>0?"ahead":""):"";
    stats.innerHTML=stat("Neto a hoy",cop(pace.actual))+stat("Meta a hoy",monthly?cop(pace.target):"—");
    $("fixed-days").textContent=pace.elapsed+" de "+pace.days+" días hábiles · "+cutoff.slice(8)+"/"+cutoff.slice(5,7);
    const note='Días base: '+base+'. No avanzan sábados, domingos ni festivos. Si trabajas uno de esos días, el neto sí suma.';
    info.innerHTML=(monthly?
      row("Gastos fijos del mes",cop(monthly))+row("Meta neta por día",cop(monthly/pace.days))+
      row("Falta para cubrir todo el mes",cop(pace.remaining)):
      '<p>Define el monto y la fecha de pago o frecuencia de tus gastos fijos en Presupuesto.</p>')+
      '<div class="fixed-formula">'+row("Ingreso bruto",cop(totals.ing))+row("Comisiones",cop(totals.com))+
      row("Gasolina "+(S.s.gmode==="real"?"registrada":"estimada"),cop(totals.comb))+
      row("Mantenimiento "+(S.s.mmode==="real"?"registrado":"estimado"),cop(totals.mant))+'</div>'+
      '<p>Al neto no le restamos los gastos fijos ni los personales: esta comparación mide si la moto ya generó lo suficiente para cubrir los fijos.</p>'+
      '<p>'+note+'</p>'+
      (pace.excluded.length?'<ul>'+pace.excluded.map(([date,name])=>'<li>'+date.slice(8)+'/'+date.slice(5,7)+' · '+esc(name)+'</li>').join("")+'</ul>':'');
  }
  window.MotoFixedGoalView=Object.freeze({render});
  const now=new Date(),day=iso(now);
  render(now,calc([day.slice(0,7)+"-01",day,1]));
})();
