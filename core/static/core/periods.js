// Quick periods: picking a preset fills the date fields and runs the form; typing a date switches to Custom.
(function () {
  function fieldsFor(select) {
    var form = select.form;
    return (select.dataset.period || "").split(" ").map(function (n) { return form.elements[n]; });
  }
  document.querySelectorAll("select[data-period]").forEach(function (select) {
    var fields = fieldsFor(select);
    select.addEventListener("change", function () {
      var opt = select.options[select.selectedIndex];
      if (select.value === "custom") return;
      var values = select.value === "all" ? ["", ""] : [opt.dataset.start || "", opt.dataset.end || ""];
      fields.forEach(function (f, i) { if (f) f.value = values[i]; });
      if (select.form.requestSubmit) select.form.requestSubmit(); else select.form.submit();
    });
    fields.forEach(function (f) {
      if (f) f.addEventListener("input", function () { select.value = "custom"; });
    });
  });
})();
