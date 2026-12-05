# Parallel-month check and cutover checklist: design

Status: in review. Owner decisions from 2026-12-05: the parallel month is November 2026; document numbers differ between Zoho and DNB Books; Zoho's side comes from a Zoho backup zip (the format the importer reads) plus Zoho's report CSVs.

## Problem
Zoho is canceled only after the four cutover checks in the README pass. Check 1 (imported history) has the import tie-out. Checks 2 and 3 (balances, stock, and one month-end close identical in both systems) have no tool: today they would be compared by hand. Check 4 (restore drill) prints its result in a terminal and keeps nothing. Nothing in the app shows how close the company is to cutover.

## 1. Parallel-month check

Accountant, Parallel month check. Admin only.

### 1.1 Running a check
A form with:
- **Month** (default: last month). A month that hasn't ended is refused: "Pick a month that has ended."
- **Zoho backup zip** (required). From Zoho: Settings, Backup your data. The same file the importer reads.
- **Zoho reports** (each optional, CSV): Trial Balance as of the month's last day, Profit and Loss for the month, A/R Aging Summary as of the month's last day, A/P Aging Summary as of the month's last day, Inventory Summary, Inventory Valuation Summary.

Run check reads the files, compares, saves the result, and opens it. The uploaded files are not kept (the zip holds the whole company history); only the result is saved, and its PDF is made from it on request. When the check stops to ask about columns, the files wait in a temporary folder outside the backups so they need not be chosen again; they are deleted when the check runs, or after a day.

Messages: no zip, "Choose the Zoho backup zip."; a zip without Zoho's files, "This file isn't a Zoho backup zip. It needs Invoice.zip, Bill.csv, and the other files from Zoho's Backup your data."; a report that isn't text, "Couldn't read {file name}: it isn't a CSV file."

### 1.2 Document check
Six document types: invoices, bills, customer payments, vendor payments, credit notes, vendor credits.

- **Zoho side:** rows of the backup zip dated in the month, one per document (by Zoho's ID column), not void. Zoho's backup marks voids only on invoices and bills (Invoice Status, Bill Status); its payments and credits have no status column, so all of them count. The amount is the document's Total (Amount for payments), read the way the import tie-out reads it.
- **DNB side:** documents dated in the month, not void and not deleted. The amount is the document total (amount for payments).
- **Party:** Zoho's Customer Name or Vendor Name against the DNB customer or vendor name, ignoring case and spaces at either end.

Numbers differ between the systems, so documents are paired in passes, each pair used once, within one party and one type:
1. Bills only: vendor invoice number in DNB equals Zoho's Bill Number (ignoring case and spaces), whatever the date and amount.
2. Same date and same amount.
3. Same amount, dates up to 7 days apart: **Date differs**.
4. Same date, different amount: **Amount differs**.
5. What is left: **Only in Zoho** or **Only in DNB Books**.

Within a pass, candidates pair oldest first, then by DNB number. A pair from pass 1 can still show Date differs or Amount differs.

The page shows, per type: count and total on each side, the difference, and every row that isn't an exact match (party, Zoho number and date and amount, DNB number and date and amount, the result). Exact matches are folded under "N match". Each DNB number links to its document.

### 1.3 Report check
The same comparisons as the import tie-out (`migration/tieout.py`), for the chosen month:
- Trial balance as of the last day, balance-sheet accounts only (the tie-out's rule: Zoho's trial balance for a date leaves income and expense at 0.00).
- Profit and loss for the month, account by account, and net income.
- A/R aging total and A/P aging total as of the last day.
- Inventory quantity and value per SKU, as of the last day. A SKU at zero on both sides is left out.

On Zoho's profit and loss, the Gross Profit and Operating Profit rows are skipped, and its Net Profit/Loss row (or Net Profit, Net Loss, Net Income) is compared with net income.

Zoho accounts are matched to DNB accounts by name (the import kept Zoho's names). A Zoho account with no DNB account of that name is listed as "Not in DNB Books' chart of accounts".

### 1.4 Reading Zoho's report CSVs
Zoho's report exports have title rows above the header and total rows below the data. The header is the first row that holds a known column name for that report. Rows whose first column is empty, "Total", or starts with "Total for" are skipped. Known names (case and spaces ignored):

| Report | Columns |
|---|---|
| Trial balance | Account (or Account Name); Debit (or Net Debit); Credit (or Net Credit) |
| Profit and loss | Account (or Account Name); Amount (or Total) |
| A/R and A/P aging | Total (or Balance Due) |
| Inventory summary | SKU; Quantity (or Quantity On Hand, Stock On Hand, Closing Stock) |
| Inventory valuation | SKU; Value (or Inventory Asset Value, Closing Value, Asset Value) |

For the agings, the report total is the row named "Total" when there is one, otherwise the sum of the data rows.

A remembered choice is tried before the usual names, and the usual names still work. When no known heading is found, the columns offered come from the first row as wide as the widest row near the top. When a column can't be found, the check isn't run and the form shows: "Couldn't read {file name}: there is no {column} column. Columns found: {columns}." with a dropdown of the found columns for each missing one. Run check again uses the choices, and they are remembered for that report.

Amounts may carry commas, a dollar sign, or parentheses for a negative; "-" reads as 0.00. An amount that can't be read stops the check: "Couldn't read {file name}: '{text}' isn't an amount."

A section heading row with no amounts (for example "Assets" in the trial balance) is skipped.

Report lines that differ are listed; matching lines fold under "Show the N matching lines" (the PDF gives the count only).

### 1.5 Result
- **Passed:** all six reports provided, every report row matches, and every document is an exact match.
- **Differences:** something doesn't match.
- **Incomplete:** nothing differs but a report wasn't provided ("Not provided" on its check).

Past checks are listed newest first: month, run at, run by, result, PDF. Download PDF gives the whole result.

## 2. Restore drill record
Every restore drill (the monthly scheduler run and the command) saves its result: when, passed or failed, backup file, message. Nothing else about the drill changes.

## 3. Cutover checklist

Accountant, Cutover. Admin only.

### 3.1 The four checks, worked out from the books
| Check | Passes when |
|---|---|
| 1. Imported history matches Zoho | The latest real (not dry-run) import succeeded with its tie-out passed. Links its report PDF. A database with no import reads "No import on record." |
| 2. Balances and stock match at cutover | The latest parallel-month check has A/R, A/P, inventory quantity, and inventory value all matching. |
| 3. One month-end close matches | A parallel-month check passed for a month that is closed in Month close. |
| 4. A backup restore drill succeeds | The latest restore drill passed, within the last 35 days. |

Each shows Passed, Not yet, or Failed, with the date and a link to the evidence.

### 3.2 Steps done by hand
The catch-up steps from the README, then "Zoho canceled", each with a tick box. Ticking saves who and when, with an optional note; unticking asks for a reason, which is kept. The steps:
1. Back up, dry-run the import, read the tie-out, import.
2. Enter the purchase bills missing since the export.
3. Enter the sales missing since the export.
4. Finish the opening bank and card reconciliations.
5. Link the banks with Plaid or import statement files.
6. Work the bank inbox up to date.
7. Reconcile each month since the export.
8. Set up handling and bill the listed unbilled orders.
9. Count stock and enter the count.
10. Run the parallel month and close it in both systems.
11. Zoho canceled.

### 3.3 Ready banner
When checks 1 to 4 pass and steps 1 to 10 are ticked: "Ready to cancel Zoho." Otherwise: "Not ready: {n} checks and {m} steps to go." ("1 check", "1 step" when one is left.) Unticking without a reason: "Enter a reason."

## Out of scope
- Pairing documents by hand, or editing documents from the check.
- Reading XLSX or PDF reports (CSV only; Zoho offers CSV for these reports).
- Comparing sales orders, purchase orders, journals, deposits, transfers, and stock adjustments one by one (they show in the trial balance).
- Keeping the uploaded Zoho files.
- Anything on the Home screen.
