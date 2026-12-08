/* Colombian national holidays: Ley 51 de 1983, art. 1.
   https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_0051_1983.htm */
globalThis.MotoFixedGoal=(()=>{
  const cache=new Map(), date=(y,m,d)=>new Date(Date.UTC(y,m-1,d));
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
  function calendar(month,base,until=""){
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
    const days=Math.max(1,Math.min(base,plain)-excluded.length);
    return {days,elapsed:Math.min(days,elapsed),businessDays:plain-excluded.length,excluded};
  }
  function pace(month,base,today,fixed,net){
    const cal=calendar(month,base,today);
    const target=Math.round(fixed*cal.elapsed/cal.days), actual=Math.round(net);
    return {...cal,target,actual,delta:actual-target,remaining:Math.max(0,Math.round(fixed)-actual)};
  }
  function annual(year,base){
    if(!Number.isInteger(year)||year<1984||year>9999)return [];
    const map=holidays(year);
    return Array.from({length:12},(_,i)=>{
      const month=year+"-"+String(i+1).padStart(2,"0");
      const value=calendar(month,base);
      const dates=[...map].filter(([day])=>day.startsWith(month+"-")).sort(([a],[b])=>a.localeCompare(b))
        .map(([day,name])=>({day,name,weekday:weekday(new Date(day+"T00:00:00Z"))}));
      return {month,days:value.days,businessDays:value.businessDays,dates};
    });
  }
  return Object.freeze({calendar,pace,annual});
})();
