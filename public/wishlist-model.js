/* Monetary rules for Lista secreta. All amounts are whole COP. */
globalThis.MotoWishlistModel=(()=>{
  const LIMIT=9999999999, MAX_ITEMS=100;
  const whole=(n,lo=0)=>Number.isSafeInteger(n)&&n>=lo&&n<=LIMIT;
  const empty=()=>({items:[],cushion:0,liquid:[],checked:null});
  const nameOk=s=>typeof s==="string"&&s.trim().length>0&&s.length<=80;
  const valid=value=>{
    if(!value||!Array.isArray(value.items)||value.items.length>MAX_ITEMS||
      !whole(value.cushion)||!Array.isArray(value.liquid)||value.liquid.length>100||
      value.liquid.some(key=>typeof key!=="string"||!key||key.length>200)||
      new Set(value.liquid).size!==value.liquid.length) return false;
    if(value.checked!==null&&(!value.checked||!/^\d{4}-\d{2}-\d{2}$/.test(value.checked.date)||
      typeof value.checked.signature!=="string"||value.checked.signature.length>26000))return false;
    const keys=new Set();
    return value.items.every(item=>{
      if(!item||typeof item.id!=="string"||!/^[a-z0-9-]{6,64}$/.test(item.id)||keys.has(item.id)||
        !nameOk(item.name)||!whole(item.price,1)||!whole(item.saved)||item.saved>item.price||
        ![1,2,3].includes(item.priority)||
        (item.bought!==undefined&&(!Number.isSafeInteger(item.bought)||item.bought<=0||item.saved!==0))) return false;
      keys.add(item.id);return true;
    });
  };
  function capacity({available,liquid,legacy=0,flexible=0,allocated=0,cushion=0,obligations=0,provisional=false}){
    const numbers=[available,liquid,legacy,flexible,allocated,cushion,obligations];
    if(numbers.some(n=>!Number.isFinite(n)||!Number.isSafeInteger(Math.floor(n))))return {gate:"unavailable",free:0,base:0,reserved:0};
    const base=Math.max(0,Math.floor(Math.min(available-legacy,liquid)));
    const reserved=Math.ceil(flexible+cushion+allocated);
    const gate=obligations>0?"budget":provisional?"unavailable":null;
    return {gate,base,reserved,free:gate?0:Math.max(0,base-reserved)};
  }
  function canBuy(state,item,amount,accountBalance){
    return !state.gate&&whole(amount,1)&&Number.isSafeInteger(accountBalance)&&accountBalance>=amount&&
      amount<=state.free+item.saved && amount<=Math.max(0,state.base-state.reserved+item.saved);
  }
  return Object.freeze({LIMIT,MAX_ITEMS,whole,nameOk,empty,valid,capacity,canBuy});
})();
