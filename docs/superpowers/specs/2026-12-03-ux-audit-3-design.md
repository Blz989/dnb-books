# UX audit pass 3 fixes: design

Status: the owner asked on 2026-12-03 to fix all 13 findings in the third UX audit (https://claude.ai/artifact/BxwC6E2BjiNyVVbE5XRCYP), in one PR, in three batches. No new features. Numbers match the audit.

Owner decisions on 2026-12-03:
- All 13 findings, one PR.
- Date boxes stay the browser's own date input. Only the leftover screen dates change (finding 8).
- "Add a customer or vendor from the form" goes into its own spec for review (`2026-12-03-new-contact-from-form-design.md`). It is not built in this PR.

## Batch 1: phone entry

### 1. Line tables on a phone
- Below 600 px, every line-entry table shows each line as a card: the invoice, sales order, bill (items and expenses), purchase order, credit note, vendor credit, quantity adjustment, journal entry, and recurring bill and journal forms.
- The table heading row is hidden. Each field shows its column heading above it in small muted text (from a `data-l` attribute on the cell). The line number heads the card.
- The item field takes the full width. Qty, Price, and Amount share one row. Every other field takes the full width.
- Wider screens are unchanged.

## Batch 2: document pages

### 2. The final destructive button is red
- The submit button on every void confirm page (invoice, payment, deposit, credit note, refund, bill, vendor credit, vendor payment, stock movement, transfer), the write-off page, and the delete pages uses the `danger` style.
- On an item's stock history, the Void link uses the danger text color.

### 3. Sales orders show money
- The sales order page's line table gets an Amount column (quantity × price, rounded to the cent) and a Total row, as on a purchase order.
- The sales order list shows Total by default. People who already saved their own column choice keep it.

### 4. True statuses on order pages
- The Invoices table on a sales order and the Bills table on a purchase order show the same tag as the lists: Void, Overdue, Paid, or Open.

### 5. One header and one button order on document pages
- Invoices and bills show a status tag in the line under the number, like orders do: Open, Overdue, Paid, or Void.
- On invoices, bills, sales orders, and purchase orders, the buttons run: Edit, Download PDF, other plain actions, the primary next step, then the red Void or Delete last.
- On an invoice, Packing slip and Write off move into a "More" menu (the bank inbox's menu), so the bar fits one row on a laptop.
- Not changed: the tiles at the top. Each document type keeps the figures that matter to it.

### 6. Line columns in the page's order
- Entry forms use the saved page's column order: Item, Description, Qty, Price, Amount, then Ship from and Drop-ship vendor on sales forms.
- Price, Ship from, and Amount are wide enough for their text. The sales price placeholder reads "Price".
- The Drop-ship vendor box shows only when the line's Ship from is Drop ship (with JavaScript; without it the box always shows).

## Batch 3: names and placement

### 7. Vendor payments in the sidebar
- Purchases gets a "Vendor payments" link after Pay bills. The vendor payment list, Single payment, and vendor payment pages highlight it.
- Refunds keep their current home (Payments received and the customer's history). A separate refunds list is a new screen and is out of scope.

### 8. Leftover screen dates
- Handling periods on screens read "2026-09-01 to 2026-09-15" (Home tile, Handling list and its Next button, the period and run pages, the profit panel). Bill text the handling code writes keeps the current label, since it is a document the vendor sees.
- The journal entry's Posted time and the Claude connections times read "2026-12-03 14:05".
- The audit log shows changed date values as 2026-12-03.
- Date boxes are unchanged (owner's decision).

### 9. One name per create button
- Every create button on a list reads "+ New …": "+ New journal entry", "+ New recurring bill", "+ New recurring journal entry", "+ New account", "+ New user", "+ New payment term", "+ New bank account", "+ New count", and "+ New transfer" on the inbox.
- Page titles match: "New bank account", "New count".
- Every form's add-a-line button reads "+ Add line".
- The user and payment term forms save with "Save user" and "Save payment term". The sales order form saves with "Save sales order".

### 10. Download CSV in one place
- On every report that has a CSV download, Download CSV sits at the top beside Download PDF, with the same icon, and downloads what the report currently shows (the same query as the PDF).
- The bank register report shows the CSV download it already supports.
- Cash forecast and Order profitability keep no CSV (a new export is out of scope). General ledger and FIFO cost lot tracking already export CSV once an account or item is picked, so they get the link too (corrected during the build; the first draft said they had none).
- Report table headings stay on one line.
- Below 600 px the report list starts folded on report pages, so the report comes first.

### 11. Single payment loads at once
- Picking the vendor on Single payment loads their bills, as Receive payment does. Continue stays for use without JavaScript.

### 12. Status filters match the tags
- Invoices and Bills lists: open documents show an "Open" tag. Paid uses the same tag style on both lists.
- The Status filter offers All, Open, Overdue, Paid, Void. Open means not void with a balance; Overdue means open and past due; Paid means not void with no balance.
- The "Unpaid only" and "Overdue only" checkboxes go. Old links keep working: `overdue=1` means Status Overdue and `unpaid=1` means Status Open.

### 13. Wording
- Attachments: "No files yet. Add a PDF, a receipt, or any proof that goes with this record."
- Canceling a reconciliation: "Canceled. Nothing was changed in the books."
- Item buttons: "Adjust quantity" and "Adjust value".
- Customer tile and section: "Unapplied payments and credits".
- Home: never-reconciled accounts are named "never reconciled" in the reconcile tile note, and the tile reads "Not reconciled in 40 days or never".
- Statement page title: "Statement for <customer>".
- "Type" becomes "Kind" in the Items list column and the bank register's column heading.

## Out of scope
New features (the refunds list, new CSV exports, adding contacts from forms), printed documents, Django admin.
