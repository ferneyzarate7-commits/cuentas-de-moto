import "../public/fixed-goal.js";
import assert from "node:assert/strict";
const {calendar,pace,annual,rangeMonths,isBusinessDay}=globalThis.MotoFixedGoal;
const dec=pace("2026-12","2026-12-10",1740000,600000);
assert.deepEqual([dec.days,dec.elapsed,dec.target,dec.delta,dec.remaining],[21,7,580000,20000,1140000]);
assert.deepEqual(dec.excluded.map(([d])=>d),["2026-12-08","2026-12-25"]);
assert.equal(pace("2026-12","2026-12-31",1740000,600000).target,1740000);
assert.equal(pace("2026-12","2026-12-08",1740000,600000).target,pace("2026-12","2026-12-07",1740000,600000).target);
assert.deepEqual(calendar("2027-01").excluded.map(([d])=>d),["2027-01-01","2027-01-11"]);
assert.ok(calendar("2027-03").excluded.some(([d,n])=>d==="2027-03-25"&&n==="Jueves Santo"));
assert.ok(calendar("2027-03").excluded.some(([d,n])=>d==="2027-03-22"&&n==="San José"));
assert.ok(!isBusinessDay("2026-08-15")&&!isBusinessDay("2026-08-17")&&isBusinessDay("2026-08-18"));
assert.equal(pace("2027-05","2027-05-02",250000,-10000).target,0);
assert.deepEqual(rangeMonths("2026-12-28","2027-01-05"),[{month:"2026-12",days:4},{month:"2027-01",days:2}]);
assert.deepEqual(rangeMonths("2026-12-25","2026-12-27"),[]);
assert.deepEqual(rangeMonths("2026-12-07","2026-12-07"),[{month:"2026-12",days:1}]);
assert.deepEqual(rangeMonths("2027-03-21","2027-03-28"),[{month:"2027-03",days:2}]);
const next=annual(2027);
assert.equal(next.length,12);
assert.deepEqual(next.slice(0,3).map(m=>m.days),[19,20,20]);
assert.equal(annual(2028)[1].days,21);
assert.ok(next[11].dates.some(h=>h.day==="2027-12-25"&&!h.weekday));
assert.deepEqual(annual(2035).map(m=>m.days),
  Array.from({length:12},(_,i)=>calendar("2035-"+String(i+1).padStart(2,"0")).days));
console.log("Meta, rangos y festivos OK");
const {generateToday,typicalBusinessKm}=globalThis.MotoFixedGoal;
const date="2026-12-09", settings={galon:18000,kmgal:120,mant:100};
const history={"2026-12-04":{km:60},"2026-12-07":{km:100},"2026-12-08":{km:300},"2026-12-05":{km:600},[date]:{km:340}};
assert.equal(typicalBusinessKm(date,history),80);
const month={ing:410000,com:10000,comb:0,mant:0};
const noExpense={km:0,gs:0,ms:0,comb:0,mant:0};
assert.equal(generateToday(date,480000,month,noExpense,settings,80).amount,100000);
const logged={...noExpense,gs:15000,comb:15000,fuelRecorded:true};
assert.equal(generateToday(date,480000,{...month,comb:15000},logged,settings,80).amount,95000);
assert.equal(generateToday(date,480000,{...month,comb:45000},logged,settings,80).amount,125000);
assert.equal(generateToday(date,480000,month,noExpense,settings,0).amount,null);
for(const excluded of ["2026-12-08","2026-12-12","2026-12-13"])assert.equal(generateToday(excluded,480000,month,noExpense,settings,80),null);

// With the $15,000 joint charge already paid, do not add $15,000 of wear again.
const ahead={...month,ing:513000,comb:15000};
const result=generateToday(date,480000,ahead,logged,settings,150);
assert.deepEqual([result.amount,result.surplus,result.costs,result.covered],[0,8000,15000,true]);
// Neither missing rates nor a lack of mileage prevent using a real payment.
assert.equal(generateToday(date,480000,ahead,logged,{...settings,kmgal:0},0).surplus,8000);
const maintenanceOnly={...noExpense,ms:7000,mant:7000,maintenanceRecorded:true};
assert.equal(generateToday(date,480000,{...month,mant:7000},maintenanceOnly,settings,80).amount,99000);
const combinedUnderMaintenance={...maintenanceOnly,runningCostRecorded:true};
assert.equal(generateToday(date,480000,{...month,mant:7000},combinedUnderMaintenance,settings,80).amount,87000);
// A manually unposted or scheduled cost is handled by the paid-record filter upstream.
