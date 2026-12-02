// Live line amounts and totals on invoice, sales order, bill, and purchase order forms. Display only: the saved
// document does its own math. A blank price uses the number in its placeholder, as saving does.
document.addEventListener("DOMContentLoaded", function () {
  var box = document.querySelector("[data-doc-total]");
  if (!box) return;
  var form = box.closest("form");
  function num(text) {
    var m = String(text || "").replace(/,/g, "").match(/-?\d+(\.\d+)?/);
    return m ? Number(m[0]) : NaN;
  }
  function cents(x) { return Math.round(x * 100 + (x >= 0 ? 1e-9 : -1e-9)) / 100; }
  function money(x) { return x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function update() {
    var subtotal = 0;
    form.querySelectorAll("table[data-total] tbody tr").forEach(function (tr) {
      var cell = tr.querySelector("[data-amount]");
      var q = num((tr.querySelector("input[name$='-quantity']") || {}).value);
      var priceBox = tr.querySelector("input[name$='-price']");
      var p = priceBox ? (priceBox.value.trim() ? num(priceBox.value) : num(priceBox.placeholder)) : NaN;
      var amount = isNaN(q) || isNaN(p) ? null : cents(q * p);
      if (cell) cell.textContent = amount === null ? "" : money(amount);
      if (amount !== null) subtotal += amount;
    });
    form.querySelectorAll("table[data-total-amounts] input[name$='-amount']").forEach(function (input) {
      var a = num(input.value);
      if (!isNaN(a)) subtotal += cents(a);
    });
    var adjInput = form.querySelector("input[name='adj-amount']");
    var adj = adjInput ? num(adjInput.value) : NaN;
    if (isNaN(adj)) adj = 0;
    box.querySelector("[data-subtotal]").textContent = money(cents(subtotal));
    var adjRow = box.querySelector("[data-adj-row]");
    if (adjRow) { adjRow.hidden = !adjInput; box.querySelector("[data-adj]").textContent = money(adj); }
    box.querySelector("[data-grand]").textContent = money(cents(subtotal + adj));
  }
  form.addEventListener("input", update);
  form.addEventListener("change", update);
  update();
});
