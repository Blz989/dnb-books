// Pages with several Save buttons (forms marked data-section): pressing one section's Save while another section
// has unsaved changes stops once and names that section; leaving the page with unsaved changes asks first.
document.addEventListener("DOMContentLoaded", function () {
  var forms = Array.prototype.slice.call(document.querySelectorAll("form[data-section]"));
  if (forms.length < 2) return;
  var dirty = new Set(), submitting = false;
  forms.forEach(function (f) {
    f.addEventListener("input", function () { dirty.add(f); });
    f.addEventListener("change", function () { dirty.add(f); });
    f.addEventListener("submit", function (e) {
      var others = forms.filter(function (o) { return o !== f && dirty.has(o); });
      var note = f.querySelector(".unsaved-note");
      if (others.length && !f.dataset.confirmed) {
        e.preventDefault();
        if (!note) { note = document.createElement("div"); note.className = "banner warning unsaved-note"; note.setAttribute("role", "alert"); f.appendChild(note); }
        note.textContent = "You also changed the " + others.map(function (o) { return o.dataset.section; }).join(" and ") + " section" +
          ". This button saves only the " + f.dataset.section + " section, so those changes would be lost. Save them first, or press it again to save only this section.";
        f.dataset.confirmed = "1";
        return;
      }
      submitting = true;
    });
  });
  window.addEventListener("beforeunload", function (e) {
    if (submitting || !dirty.size) return;
    e.preventDefault(); e.returnValue = "";
  });
});
