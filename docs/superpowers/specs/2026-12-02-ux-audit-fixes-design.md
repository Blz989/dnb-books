# UX audit fixes: design

Status: the owner asked on 2026-12-02 to "fix everything" in the UX audit (https://claude.ai/artifact/AqCu9cZVDEjG8Q5Qy5wJfy). No new features. Each item below is one audit finding; the number matches the audit.

## 1. Sidebar shows every group
- Groups start closed, except the group holding the current page. On Home and Reports every group starts closed, so all six headings and Settings fit a 768 px tall screen.
- A group the user opens stays open on later pages (remembered per browser, key `dnb-nav-open`). The old "remember closed groups" key is no longer read.
- Without JavaScript every group stays open, as today.
- Links are 1 px tighter (5 px top and bottom padding).

## 2. Totals on entry forms; 7. one item picker; 6. dropdown placeholders
- Invoice, sales order, bill, and purchase order forms get an Amount column (quantity × price, rounded to the cent) and a footer: Subtotal, Adjustment (when the form has one), Total. Bills add their expense lines to the subtotal. The figures update as you type and are display only; the saved document still does its own math.
- A line with a blank price uses the price shown in its placeholder for the preview (the item's price or cost, as on save).
- Picking an item fills its price when the price box is empty: the sale price on invoices and sales orders, the purchase cost on bills and purchase orders.
- Invoices and sales orders use the bill form's picker: type a name or SKU, choose from the list, and the field reads "Item name (SKU)". The server accepts a SKU, a name, or that label, with the bill form's messages for "more than one item is named …".
- Every dropdown's empty first choice says what to pick instead of "---------": "Choose a customer", "Choose a vendor", "Choose an account" (any field ending in account), "No category", and "Choose one" for anything else.

## 3. Bank inbox
- Each row shows one primary button: Confirm when there is a suggestion, otherwise Choose (opens Change). The other actions (Change, Transfer, Pay bills or Receive payment, Exclude) move into a "More" menu on the row.
- The match score reads "80% match".
- "Confirm ticked rows" also appears above the table.
- Below 600 px each row becomes a card: date and amount, description, suggestion, then the buttons on their own line.

## 4. Document action bars; 15. empty sections
- On invoices, bills, payments, vendor payments, credit notes, vendor credits, deposits, refunds, sales orders, and purchase orders: Void and Delete are red (the existing `danger` style) and last.
- The likely next step is primary: Receive payment on an invoice with a balance, Pay on a bill with a balance, Invoice on an open sales order, Bill on an open purchase order.
- Receive payment and Write off are hidden on a paid invoice; Pay is hidden on a paid bill.
- On invoice and bill pages, "Handling billed" and "Revisions" show as one line of text when empty ("Not billed yet.", "This invoice hasn't been edited.") instead of an empty table.

## 5. Reports page
- The page lists every report in its groups across the full width, in columns, with "Find a report" filtering them. The six most used stay as tiles at the top. The left panel is removed from the index page only.
- On report pages (owner's choice on 2026-12-02) the left list stays, and its groups fold: only the current report's group opens; a group the user opens stays open (key `dnb-report-groups-open`). Searching opens every group with a match and hides the rest; clearing the search restores the groups. The current report scrolls into view.
- "«" hides the list to a thin "Reports »" strip, remembered per browser (key `dnb-report-list`). Wide reports (FIFO cost lot tracking, Bank register) now have the list too and start with it hidden until the user chooses.

## 8. Phone page headers
- Below 600 px the page actions sit on their own row under the title and wrap.

## 9. One date format on screens
- Screens show dates as 2026-11-27. The home greeting keeps "Tuesday, December 1, 2026". Times keep "2026-11-27 14:05". Printed documents (invoice, PO, statement, check, report PDFs) are unchanged: they are what customers and vendors receive.

## 10. Home repeats
- On Home, the banners stay (they are for problems that need action today, and existing tests pin them). The backup tile stops repeating the banner's sentence and keeps its status word and Back up now button. The below-zero tile is a count, not a repeat of the sentence, and stays.

## 11. Labels for line inputs; 12. tap targets; 13. theme switch contrast
- Inputs and dropdowns in line tables get a hidden label from their column heading and line number ("Line 2 Qty").
- Below 600 px, list links, sort headings, and small buttons get at least 32 px of tap height.
- The unselected theme switch labels pass 4.5:1 contrast in both themes.

## 14. Pay bills
- "Show bills" is a plain button; Pay is the one primary button.
- Paid from starts on the account used for the last vendor payment.

## Out of scope
New features, printed document layouts, Django admin screens.

## Pass 2 (second audit, https://claude.ai/artifact/8gGNTTTVWYEQyfdjTJFRv8)

Owner asked on 2026-12-02 to fix all 14 pass-2 findings in this PR. Numbers match the pass-2 audit.

1. Receive payment: when money would be left unapplied and the customer has open invoices, the save is checked and rolled back, and the page asks: "Leave it as credit, or apply it oldest first?" with both buttons. Every other check speaks first. A payment with no open invoices, or one fully applied, saves as before. Amount is the first field, and picking the customer loads their invoices at once.
2. Settings pages with several Save buttons (Sales, Purchasing, Items): pressing one section's Save while another section has unsaved changes stops once and names that section; pressing again saves only this section. Leaving the page with unsaved changes asks first.
3. Month close: each open month shows Ready to close, or Not ready with what blocks it. The current month shows In progress and no Close month button. Close month is primary on a ready month.
4. Tables on record pages keep dates, amounts, and document numbers on one line.
5. After a failed save, the red box at the top lists every error, including field errors further down; fields and lines with problems are outlined; the cursor goes to the first problem.
6. A "Skip to content" link appears on the first Tab.
7. Empty lists with no filter say "No invoices yet." and "No items yet."; Vendor balances says "Nothing is owed to vendors on this date."
8. A return to a vendor reads "Return to vendor" in stock history.
9. Accounts never reconciled say "Never reconciled".
10. The payments page is titled "Payments received"; customer, vendor, item, and bank account forms say Save customer, Save vendor, Save item, Save bank account.
11. An unknown item reads "Line N: no item matches X. Pick one from the list."
12. (With 1.)
13. A new install shows one Getting started list in order instead of three banners.
14. Links inside sentences are underlined.

