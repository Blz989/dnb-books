// After a failed save: list every field error in the red box at the top (so none hides at the bottom of a long
// form), outline the fields and lines with problems, and put the cursor on the first one.
document.addEventListener("DOMContentLoaded", function () {
  var fieldErrors = Array.prototype.filter.call(document.querySelectorAll(".field-error"), function (e) { return e.textContent.trim(); });
  var banner = document.querySelector("main .banner.error, .content .banner.error");
  var lineRows = [];
  if (banner) {
    (banner.textContent.match(/Line (\d+):/g) || []).forEach(function (m) { lineRows.push(parseInt(m.slice(5), 10)); });
  }
  if (!fieldErrors.length && !lineRows.length) return;
  var targets = [];
  if (fieldErrors.length) {
    var form = fieldErrors[0].closest("form");
    if (!banner && form) {
      banner = document.createElement("div");
      banner.className = "banner error";
      banner.setAttribute("role", "alert");
      banner.appendChild(document.createElement("div"));
      form.parentNode.insertBefore(banner, form);
    }
    var list = banner.querySelector("div") || banner;
    fieldErrors.forEach(function (e) {
      var row = e.closest(".form-row") || e.parentNode;
      var field = row.querySelector("input:not([type=hidden]), select, textarea");
      var label = row.querySelector("label");
      if (field) { field.classList.add("has-error"); field.setAttribute("aria-invalid", "true"); targets.push(field); }
      var msg = e.textContent.trim(), name = label ? label.textContent.trim() : "";
      var text = name && msg.toLowerCase().indexOf(name.toLowerCase()) !== 0 ? name + ": " + msg : msg;
      if (banner.textContent.indexOf(e.textContent.trim()) === -1) {
        var d = document.createElement("div"); d.textContent = text; list.appendChild(d);
      }
    });
  }
  // "Line N" counts the lines that have something typed in them, as the server does.
  var table = document.getElementById("doc-lines");
  if (table && lineRows.length) {
    var filled = Array.prototype.filter.call(table.querySelectorAll("tbody tr"), function (tr) {
      return Array.prototype.some.call(tr.querySelectorAll("input:not([type=hidden])"), function (i) { return i.value.trim(); });
    });
    lineRows.forEach(function (n) {
      var tr = filled[n - 1];
      if (!tr) return;
      tr.classList.add("row-error");
      targets.push(tr.querySelector("input:not([type=hidden])"));
    });
  }
  // The cursor goes to the first problem from the top of the page.
  targets = targets.filter(Boolean).sort(function (a, b) { return a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1; });
  if (targets.length) targets[0].focus();
});
