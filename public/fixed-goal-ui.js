(() => {
  "use strict";
  const stat=(title,value)=>'<span class="fixed-metric"><span>'+title+'</span><strong>'+value+'</strong></span>';
  const current=$("home-fixed-progress"), status=$("fixed-status"), stats=$("fixed-metrics"), info=$("fixed-breakdown");
  function render(today, totals){
    const cutoff=iso(today),month=cutoff.slice(0,7),base=S.s.dias||26;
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
