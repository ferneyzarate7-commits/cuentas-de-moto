import "../public/fixed-goal.js";
import assert from "node:assert/strict";
const {calendar,pace}=globalThis.MotoFixedGoal;
const dec=pace("2026-12",20,"2026-12-10",1440000,600000);
assert.equal(dec.days,18);
assert.equal(dec.elapsed,7);
assert.equal(dec.target,560000);
assert.equal(dec.delta,40000);
assert.equal(dec.remaining,840000);
assert.deepEqual(dec.excluded.map(([d])=>d),["2026-12-08","2026-12-25"]);
assert.equal(pace("2026-12",20,"2026-12-31",1440000,600000).target,1440000);
assert.equal(pace("2026-12",20,"2026-12-08",1440000,600000).target,400000);
assert.deepEqual(calendar("2027-01",20).excluded.map(([d])=>d),["2027-01-01","2027-01-11"]);
assert.ok(calendar("2027-03",20).excluded.some(([d,n])=>d==="2027-03-25"&&n==="Jueves Santo"));
assert.ok(calendar("2027-03",20).excluded.some(([d,n])=>d==="2027-03-22"&&n==="San José"));
assert.ok(!calendar("2026-08",20).excluded.some(([d])=>d==="2026-08-15")); // Asunción falls on Saturday, observed Monday.
assert.ok(calendar("2026-08",20).excluded.some(([d])=>d==="2026-08-17"));
assert.equal(pace("2027-05",20,"2027-05-02",250000,-10000).target,0);
console.log("Meta y festivos OK");
const next=MotoFixedGoal.annual(2027,20);
assert.equal(next.length,12);
assert.deepEqual(next.slice(0,3).map(m=>[m.businessDays,m.days]),[[19,18],[20,20],[20,17]]);
assert.equal(MotoFixedGoal.annual(2028,20)[1].businessDays,21);
assert.ok(MotoFixedGoal.annual(2027,20)[11].dates.some(h=>h.day==="2027-12-25"&&!h.weekday));
assert.deepEqual(MotoFixedGoal.annual(2035,20).map(m=>m.days),
  Array.from({length:12},(_,i)=>calendar("2035-"+String(i+1).padStart(2,"0"),20).days));
