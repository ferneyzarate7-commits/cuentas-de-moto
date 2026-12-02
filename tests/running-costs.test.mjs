import test from "node:test";
import assert from "node:assert/strict";
import "../public/running-costs.js";
const RunningCosts = globalThis.RunningCosts;
test("redondea el gasto hacia arriba a miles", () => {
  assert.equal(RunningCosts.roundExpenseUp(26008), 27000);
  assert.equal(RunningCosts.roundExpenseUp(26000), 26000);
});
test("redondea los gastos fijos por jornada al múltiplo de diez mil más cercano", () => {
  assert.equal(RunningCosts.evaluateDailyNet(0, 0, 0, 76100).threshold, 80000);
});
test("solo califica el neto estrictamente por encima del umbral", () => {
  assert.equal(RunningCosts.evaluateDailyNet(121000, 26000, 8000, 76100).qualifies, true);
  assert.equal(RunningCosts.evaluateDailyNet(114000, 26000, 8000, 76100).qualifies, false);
});
test("no duplica el gasto del concepto en la misma fecha", () => {
  const records = [];
  const first = RunningCosts.ensureTodayExpense(records, "2026-12-02", 26008, 101);
  const second = RunningCosts.ensureTodayExpense(records, "2026-12-02", 27000, 102);
  assert.equal(first.created, true);
  assert.equal(second.created, false);
  assert.equal(records.length, 1);
  assert.equal(records[0].v, 27000);
  assert.equal(records[0].c, "Moto");
  assert.equal(records[0].d, "Gasolina y mantenimiento");
});
