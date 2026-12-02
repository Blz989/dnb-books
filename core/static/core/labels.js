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
