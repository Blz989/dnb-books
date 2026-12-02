// Give inputs in line tables a name screen readers can read ("Qty, line 2"), taken from the column heading.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("table.data").forEach(function (table) {
    var heads = Array.prototype.map.call(table.querySelectorAll("thead th"), function (th) { return th.textContent.trim(); });
    if (!heads.length) return;
    table.querySelectorAll("tbody tr").forEach(function (tr, row) {
      Array.prototype.forEach.call(tr.children, function (td, col) {
        td.querySelectorAll("input:not([type=hidden]), select, textarea").forEach(function (el) {
          if (el.getAttribute("aria-label") || (el.labels && el.labels.length) || !heads[col]) return;
          el.setAttribute("aria-label", heads[col] + ", line " + (row + 1));
        });
      });
    });
  });
});

// Keep dates, amounts, and document numbers on one line in every table; only text columns wrap.
document.addEventListener("DOMContentLoaded", function () {
  var oneLine = /^(\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?|-?[\d,]+\.\d{2,4}|[A-Z]{1,6}-\d{3,}|-?\d+)$/;
  document.querySelectorAll("table.data td").forEach(function (td) {
    if (td.children.length > 1) return;
    if (oneLine.test(td.textContent.trim())) td.classList.add("nowrap-auto");
  });
});
