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

// Phones show each line of an entry table as a card (app.css, table.line-entry). Each cell gets its column heading
// as data-l so the card can show it above the field; the "#" cell becomes the card's "Line 2" heading.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("table.line-entry").forEach(function (table) {
    var heads = Array.prototype.map.call(table.querySelectorAll("thead th"), function (th) { return th.textContent.trim(); });
    table.querySelectorAll("tbody tr").forEach(function (tr) {
      Array.prototype.forEach.call(tr.children, function (td, col) {
        if (heads[col] === "#") td.classList.add("ln");
        else if (heads[col]) td.dataset.l = heads[col];
      });
    });
  });
});
