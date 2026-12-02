(function (root, factory) {
  const helpers = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = helpers;
  else root.RunningCosts = helpers;
})(globalThis, function () {
  const CONCEPT = "Gasolina y mantenimiento";
  function evaluateDailyNet(grossIncome, motorcycleExpenses, commissions, fixedPerWorkday) {
    const net = (Number(grossIncome) || 0) - (Number(motorcycleExpenses) || 0) - (Number(commissions) || 0);
    const threshold = Math.round((Number(fixedPerWorkday) || 0) / 10000) * 10000;
    return {net, threshold, qualifies: net > threshold};
  }
  function roundExpenseUp(value) { return Math.ceil((Number(value) || 0) / 1000) * 1000; }
  function findTodayExpense(records, date) { return records.find(record => record.f === date && record.d === CONCEPT); }
  function ensureTodayExpense(records, date, amount, id) {
    const existing = findTodayExpense(records, date);
    if (existing) return {record: existing, created: false};
    const value = roundExpenseUp(amount);
    if (!(value > 0)) return {record: null, created: false};
    const record = {id, f: date, c: "Moto", d: CONCEPT, v: value};
    records.push(record);
    return {record, created: true};
  }
  return {CONCEPT, evaluateDailyNet, roundExpenseUp, findTodayExpense, ensureTodayExpense};
});
