# New customer or vendor from a document form: design

Status: proposed on 2026-12-03 from the third UX audit (https://claude.ai/artifact/BxwC6E2BjiNyVVbE5XRCYP). Not built. The owner reviews this before any plan is written.

## Problem
Entering an invoice for someone who isn't a customer yet means leaving the form, adding the customer, and starting the invoice again. The same happens with vendors on bills and purchase orders.

## Proposal
- Beside the Customer box on the invoice, sales order, and credit note forms, a "+ New customer" link opens a short form on the same page: Name (required), Email, Phone, Payment terms.
- Saving it creates the customer, closes the short form, and selects the new customer in the Customer box. Lines already typed stay.
- The vendor forms (bill, purchase order, vendor credit) get the same "+ New vendor" link with Name, Email, Phone, Payment terms, and 1099.
- Everything else about the customer or vendor (addresses, default accounts, tax ID) is added later on its own page.
- Without JavaScript the link opens the normal New customer page in a new tab.

## Rules
- The short form uses the same form class, validation, and messages as the full New customer and New vendor pages.
- The same people who can open those pages can use it.

## Questions for the owner
1. Should the short form ask for the billing address too? Invoices print it.
2. Should it be on the sales order and credit note forms as well, or only on invoices and bills?

## Out of scope
Editing a customer or vendor from a form.
