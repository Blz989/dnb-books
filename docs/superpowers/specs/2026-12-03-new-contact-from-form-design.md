# New customer or vendor from a document form: design

Status: proposed on 2026-12-03 from the third UX audit (https://claude.ai/artifact/BxwC6E2BjiNyVVbE5XRCYP). Approved by the owner on 2026-12-05 with the answers below. Plan: `docs/superpowers/plans/2026-12-05-new-contact-from-form.md`.

## Problem
Entering an invoice for someone who isn't a customer yet means leaving the form, adding the customer, and starting the invoice again. The same happens with vendors on bills and purchase orders.

## Owner's answers (2026-12-05)
1. The short form asks for the billing address too. Invoices print it.
2. It goes on all six forms: invoice, sales order, credit note, bill, purchase order, and vendor credit (both the return and the credit without a return).

## Design
- Beside the Customer box on the invoice, sales order, and credit note forms, a "+ New customer" link. Beside the Vendor box on the bill, purchase order, and vendor credit forms, a "+ New vendor" link. The link shows on new and edit pages alike.
- Clicking it opens a dialog on the same page titled "New customer" (or "New vendor"):
  - Customer: Name (required), Email, Phone, Billing address, Payment terms.
  - Vendor: Name (required), Email, Phone, Address, Payment terms, Gets a 1099.
  - Buttons: "Add customer" (or "Add vendor") and "Cancel".
- Saving creates the customer or vendor, closes the dialog, adds it to the Customer (or Vendor) box, and selects it. Nothing else on the page changes: lines already typed stay, and nothing is saved on the document itself.
- A problem (a blank name, a name already used, a bad email) shows in the dialog under its field, with the same message as the full New customer or New vendor page. The dialog stays open.
- Everything else (ship-to address, contact name, resale certificate, default expense account, tax ID, notes) is added later on the customer's or vendor's own page.
- Without JavaScript, the link opens the full New customer or New vendor page in a new tab.
- On a phone the dialog fills the width of the screen.

## Rules
- The short forms are the full pages' form classes (`CustomerForm`, `VendorForm`) limited to the fields above, so validation and messages are the same.
- Only people who can open the full New customer or New vendor page see the link and can use the dialog (`contacts.add_customer`, `contacts.add_vendor`). Anyone else gets the usual permission error.
- New customers and vendors are active, with the payment terms chosen (Net 30 when left as is).
- The audit log records the new customer or vendor like one added from its own page.

## Out of scope
Editing a customer or vendor from a form. Adding contacts from Claude (it already has save_customer and save_vendor).
