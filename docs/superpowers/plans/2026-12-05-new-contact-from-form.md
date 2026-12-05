# New customer or vendor from a document form: plan

Spec: `docs/superpowers/specs/2026-12-03-new-contact-from-form-design.md`.
PR title: "New customer and vendor from document forms"

## Global Constraints
- The short forms subclass `CustomerForm` and `VendorForm`; no duplicated validation.
- Same permissions as the full New pages. A user without them sees no link and gets 403 from the endpoints.
- Nothing on the document form is submitted or lost when the dialog is used.
- No new dependencies; plain JavaScript in `core/static/core/quick_contact.js`.
- Light and dark themes both read well; the dialog fits a phone.

## Review Focus
- CSRF is checked on the dialog POST.
- The new option is added to the right select and selected; a change event fires so other scripts see it.
- Without JavaScript the link is a plain link to the full page with `target="_blank"`.

## Task 1: Short forms and endpoints
Interfaces:
```python
# contacts/forms.py
class QuickCustomerForm(CustomerForm)   # fields: name, email, phone, billing_address, terms
# purchasing/forms.py
class QuickVendorForm(VendorForm)       # fields: name, email, phone, address, terms, is_1099
# contacts/views.py  -> URL name contacts:quick-new   (/customers/quick-new/)
# purchasing/views/vendors.py -> URL name vendors:quick-new (/vendors/quick-new/)
# GET: the dialog's form as an HTML fragment.
# POST valid: 201 JSON {"id": int, "name": str}. POST invalid: 400 with the fragment and its errors.
```
- [x] Failing tests `tests/test_quick_contact.py`: GET returns the fragment with exactly the spec's fields and buttons; POST creates the customer (or vendor) with those fields and returns its id and name; a blank or duplicate name returns 400 with the full page's message; a user without the add permission gets 403 on GET and POST; a POST without a CSRF token is refused; the audit log records the new record.
- [x] Implement.
- [x] Commit: `Short New customer and New vendor forms for document pages`

## Task 2: Link and dialog on the six forms
Interfaces:
```django
{# inside each form's field loop, after {{ field }} #}
{% include "contacts/_quick_new_link.html" %}   {# renders only for field.name customer/vendor and with the permission #}
```
- [x] Failing tests in `tests/test_quick_contact.py`: invoice, sales order, credit note, bill, purchase order, and vendor credit (return and allowance) pages show the link with the right text, `href` to the full New page, `target="_blank"`, and the dialog endpoint in a data attribute; the script is loaded; a user without the permission sees no link.
- [x] Implement the include, `quick_contact.js` (opens a `<dialog>`, loads the fragment, posts it with the CSRF token, adds and selects the new option, fires change), and the dialog styles.
- [x] Check in Chromium with Playwright: lines typed before stay after adding a customer; an error shows in the dialog; the new customer is selected; the document then saves with it. Screenshots (light, dark, phone, error) sent.
- [x] Commit: `New customer and New vendor from document forms`

## Task 3: Docs
- [x] README task table: adding a customer or vendor while entering a document; CLAUDE.md entry.
- [x] Commit: `Docs: new customer and vendor from document forms`
