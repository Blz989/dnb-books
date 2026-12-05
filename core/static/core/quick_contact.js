// "+ New customer" / "+ New vendor" beside a document form's Customer or Vendor box: a dialog with the short form.
// Saving adds the new record to the box and selects it; the document form itself is not touched or submitted.
// Without this script (or without <dialog>), the link opens the full New page in a new tab.
(function () {
  if (window.quickContactReady) return;
  window.quickContactReady = true;
  if (typeof HTMLDialogElement !== "function") return;
  var dialog = null;

  function getDialog() {
    if (dialog) return dialog;
    dialog = document.createElement("dialog");
    dialog.className = "quick-new-dialog";
    dialog.setAttribute("aria-label", "New contact");
    document.body.appendChild(dialog);
    dialog.addEventListener("click", function (e) {
      if (e.target.closest("[data-quick-cancel]") || e.target === dialog) dialog.close();
    });
    dialog.addEventListener("submit", save);
    return dialog;
  }

  function show(html) {
    dialog.innerHTML = html;
    var h = dialog.querySelector("h2");
    if (h) dialog.setAttribute("aria-label", h.textContent.trim());
    dialog.querySelectorAll(".field-error").forEach(function (e) {
      var field = e.closest(".form-row").querySelector("input:not([type=hidden]), select, textarea");
      if (field) { field.classList.add("has-error"); field.setAttribute("aria-invalid", "true"); }
    });
    var first = dialog.querySelector(".has-error") || dialog.querySelector("input:not([type=hidden]), select, textarea");
    if (first) first.focus();
  }

  function fail(message) {
    var form = dialog.querySelector("form");
    var note = dialog.querySelector(".quick-fail");
    if (!note) {
      note = document.createElement("div");
      note.className = "banner error quick-fail";
      note.setAttribute("role", "alert");
      form.insertBefore(note, form.querySelector(".form-row"));
    }
    note.textContent = message;
  }

  function addOption(select, id, name) {
    var option = new Option(name, id, true, true);
    var before = Array.prototype.find.call(select.options, function (o) {
      return o.value && o.text.localeCompare(name, undefined, { sensitivity: "base" }) > 0;
    });
    select.insertBefore(option, before || null);
    select.value = String(id);
    select.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function save(e) {
    e.preventDefault();
    var form = e.target, button = form.querySelector("[type=submit]");
    button.disabled = true;
    fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin" })
      .then(function (r) {
        if (r.status === 201) {
          return r.json().then(function (data) {
            var select = document.getElementById(dialog.dataset.target);
            if (select) addOption(select, data.id, data.name);
            dialog.close();
            if (select) select.focus();
          });
        }
        if (r.status === 400) return r.text().then(show);
        button.disabled = false;
        fail("It couldn't be saved. Check your connection and try again.");
      })
      .catch(function () {
        button.disabled = false;
        fail("It couldn't be saved. Check your connection and try again.");
      });
  }

  document.addEventListener("click", function (e) {
    var link = e.target.closest("a[data-quick-new]");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    getDialog();
    fetch(link.dataset.quickNew, { credentials: "same-origin" })
      .then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.text();
      })
      .then(function (html) {
        dialog.dataset.target = link.dataset.quickTarget;
        dialog.showModal();
        show(html);
      })
      .catch(function () { window.open(link.href, "_blank", "noopener"); });
  });
})();
