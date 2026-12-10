/* Colombian national holidays: Ley 51 de 1983, art. 1.
   https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_0051_1983.htm */
globalThis.MotoFixedGoal=(()=>{
  const cache=new Map(), date=(y,m,d)=>{const day=new Date(0);day.setUTCFullYear(y,m-1,d);return day;};
  const iso=d=>d.toISOString().slice(0,10);
  const add=(d,n)=>date(d.getUTCFullYear(),d.getUTCMonth()+1,d.getUTCDate()+n);
  const monday=d=>add(d,(8-d.getUTCDay())%7);
  const weekday=d=>d.getUTCDay()>0&&d.getUTCDay()<6;
  function easter(y){
    const a=y%19,b=Math.floor(y/100),c=y%100,d=Math.floor(b/4),e=b%4;
    const f=Math.floor((b+8)/25),g=Math.floor((b-f+1)/3),h=(19*a+b-d-g+15)%30;
    const i=Math.floor(c/4),k=c%4,l=(32+2*e+2*i-h-k)%7,m=Math.floor((a+11*h+22*l)/451);
    const n=h+l-7*m+114;
    return date(y,Math.floor(n/31),n%31+1);
  }
  function holidays(y){
    if(cache.has(y))return cache.get(y);
    if(cache.size>12)cache.clear();
    const fixed=[[1,1,"Año Nuevo"],[5,1,"Día del Trabajo"],[7,20,"Independencia"],[8,7,"Batalla de Boyacá"],[12,8,"Inmaculada Concepción"],[12,25,"Navidad"]];
    const moved=[[1,6,"Reyes Magos"],[3,19,"San José"],[6,29,"San Pedro y San Pablo"],[8,15,"Asunción"],[10,12,"Día de la Diversidad Étnica y Cultural"],[11,1,"Todos los Santos"],[11,11,"Independencia de Cartagena"]];
    const p=easter(y), out=new Map();
    const insert=(d,name)=>{const k=iso(d);out.set(k,out.has(k)?out.get(k)+" / "+name:name);};
    for(const [m,d,n] of fixed)insert(date(y,m,d),n);
    for(const [m,d,n] of moved)insert(monday(date(y,m,d)),n);
    insert(add(p,-3),"Jueves Santo");insert(add(p,-2),"Viernes Santo");
    for(const [delta,name] of [[39,"Ascensión"],[60,"Corpus Christi"],[68,"Sagrado Corazón"]])insert(monday(add(p,delta)),name);
    cache.set(y,out);
    return out;
  }
  function calendar(month,until=""){
    const [y,m]=month.split("-").map(Number), last=date(y,m+1,0).getUTCDate();
    const map=holidays(y),excluded=[];
    let plain=0,elapsed=0;
    for(let n=1;n<=last;n++){
      const d=date(y,m,n);
      if(!weekday(d))continue;
      plain++;
      const k=iso(d);
      if(map.has(k)){excluded.push([k,map.get(k)]);continue;}
      if(k<=until)elapsed++;
    }
    const days=plain-excluded.length;
    return {days,elapsed,excluded};
  }
  function pace(month,today,fixed,net,daily){
    const cal=calendar(month,today);
    const target=Number.isFinite(daily)?Math.min(fixed,cal.elapsed*daily):Math.round(fixed*cal.elapsed/cal.days);
    const actual=Math.round(net);
    return {...cal,target,actual,delta:actual-target,remaining:Math.max(0,Math.round(fixed)-actual)};
  }
  function annual(year){
    if(!Number.isInteger(year)||year<1984||year>9999)return [];
    const map=holidays(year);
    return Array.from({length:12},(_,i)=>{
      const month=year+"-"+String(i+1).padStart(2,"0");
      const value=calendar(month);
      const dates=[...map].filter(([day])=>day.startsWith(month+"-")).sort(([a],[b])=>a.localeCompare(b))
        .map(([day,name])=>({day,name,weekday:weekday(new Date(day+"T00:00:00Z"))}));
      return {month,days:value.days,dates};
    });
  }
  function isBusinessDay(day){
    const d=new Date(day+"T00:00:00Z");
    return weekday(d)&&!holidays(d.getUTCFullYear()).has(day);
  }
  function typicalBusinessKm(cutoff, journeys={}, entries=[]){
    const daily=new Map();
    const collect=(key,km)=>{
      const value=Number(km);
      if(typeof key!=="string"||key>=cutoff||!Number.isFinite(value)||value<=0)return;
      daily.set(key,(daily.get(key)||0)+value);
    };
    for(const [day,journey] of Object.entries(journeys))collect(day,journey?.km);
    for(const entry of entries)collect(entry.f,entry.km);
    const values=[...daily.keys()].sort().reverse().filter(isBusinessDay).slice(0,7)
      .map(day=>daily.get(day)).sort((a,b)=>a-b);
    const middle=Math.floor(values.length/2);
    return !values.length?0:values.length%2?values[middle]:(values[middle-1]+values[middle])/2;
  }
  function generateToday(cutoff, target, month, today, settings, typicalKm, roundEstimate=(value)=>value){
    if(!isBusinessDay(cutoff))return null;
    const km=Math.max(Number(today.km)||0,Number(typicalKm)||0);
    const fuelPerKm=settings.kmgal>0?Math.max(0,Number(settings.galon)||0)/settings.kmgal:0;
    const maintenancePerKm=Math.max(0,Number(settings.mant)||0);
    // A fuel charge can already cover the combined daily reserve. Do not
    // add estimated wear on top of it; keep any separately paid maintenance.
    const covered=Boolean(today.fuelRecorded || today.runningCostRecorded);
    const estimateFuel=!covered;
    const estimateMaintenance=!covered && !today.maintenanceRecorded;
    const missingKm=km<=0 && ((estimateFuel&&fuelPerKm>0)||(estimateMaintenance&&maintenancePerKm>0));
    const missingFuelRate=estimateFuel&&!(settings.kmgal>0)&&Number(settings.galon)>0;
    const estimate=(estimateFuel?km*fuelPerKm:0)+(estimateMaintenance?km*maintenancePerKm:0);
    const costs=(Number(today.gs)||0)+(Number(today.ms)||0)+roundEstimate(estimate);
    // Replace today's component once, leaving previous days intact.
    const earlierCosts=(month.comb-today.comb)+(month.mant-today.mant);
    const incomeAfterCommissions=month.ing-month.com;
    const gap=missingKm||missingFuelRate?null:Math.ceil(target-incomeAfterCommissions+earlierCosts+costs);
    return {amount:gap===null?null:Math.max(0,gap),surplus:gap===null?0:Math.max(0,-gap),
      costs,covered,missingKm,missingFuelRate};
  }
  function rangeMonths(start,end){
    if(!/^\d{4}-\d{2}-\d{2}$/.test(start)||!/^\d{4}-\d{2}-\d{2}$/.test(end)||start>end)return [];
    const [year,month]=start.split("-").map(Number), out=[], endDate=new Date(end+"T00:00:00Z");
    for(let d=date(year,month,1);d<=endDate;d=date(d.getUTCFullYear(),d.getUTCMonth()+2,1)){
      const key=iso(d).slice(0,7), before=date(d.getUTCFullYear(),d.getUTCMonth()+1,Number(start.slice(8))-1);
      const total=calendar(key,end);
      const elapsed=total.elapsed-(key===start.slice(0,7)&&start.slice(8)!=="01"?calendar(key,iso(before)).elapsed:0);
      if(elapsed)out.push({month:key,days:elapsed});
    }
    return out;
  }
  return Object.freeze({calendar,pace,annual,isBusinessDay,rangeMonths,typicalBusinessKm,generateToday});
})();
