# Cross-module stress test: design

Status: in review. Test-only: no app code, screen, or message changes.

## 1. Why
Each module already has its own random-operation test (`tests/test_sales_checks.py`, `tests/test_ap_check.py`, `tests/test_stock.py`). None of them mixes every module at once, and none checks the reports' own tie-outs (sales and purchase reports, cash flow, balance sheet against the P&L, drop-ship matching, handling profit) after random work. This test does, so a change in one module that quietly breaks another shows up before it reaches the books.

## 2. What it does
One Hypothesis test, `tests/test_books_stress.py`, in the style of the existing ones: a list of random operations applied in order, each with random dates in October and November 2026 (so backdating, month boundaries, and FIFO replays are exercised).

### 2.1 Operations (22)
- Sales: invoice (stock, non-stock, or both), edit an invoice, customer payment (with or without oldest-first applications), apply or remove a payment or credit, credit note, refund, deposit or void a deposit, bad debt write-off, void an invoice, payment, credit note, or refund.
- Purchasing: purchase order or bill from one, bill (stock lines, expense lines, a signed adjustment), edit a bill (keeping its adjustment), pay a bill (by ACH, check, or card, sometimes overpaying), vendor return credit, allowance credit, or apply one, void a bill, vendor payment, or vendor credit.
- Orders: sales order with drop-ship and stock lines plus its drop-ship POs; invoice part of an order.
- Stock: quantity adjustment, value adjustment, void a manual movement.
- Ledger: manual journal entry (rent, loan, owner draw, card expense) or void one; close or reopen October.

An operation the app refuses (its own plain-language errors, a closed month, a negative stock warning) is skipped, as a person would be stopped.

### 2.2 Checks after every operation
- A/R, undeposited funds, and A/P documents agree with the ledger (`ar_check`, `undeposited_check`, `ap_check`).
- No open document has a voided entry (`sales.checks.document_check`, `purchasing.checks.document_check`).
- Stock invariants hold (`items.stock.check_invariants`).
- Trial balance debits equal credits; balance sheet assets equal liabilities and equity.
- Inventory valuation equals the inventory accounts.

### 2.3 Checks at the end
- Drop-ship matching equals a rebuild from scratch (allocations and billed flags), and the order profit page's as-of replay allocates the same quantities.
- Handling: profit is net sales less cost, handling owed is never below zero, and the order page agrees with the order list.
- For October, November, and both: sales by customer, purchases by vendor, sales by item, purchases by item, and cash flow each show a zero difference; the sales report's written-off total equals the bad debt account's activity; the balance sheet's current-year earnings move by the P&L's net income.
- At each month end: A/R and A/P agings and inventory valuation tie out, and the month has no close problems.
- Every third day: A/R, undeposited, and A/P checks as of that day.

### 2.4 A fixed scenario
Random lists rarely build a drop-ship order, bill it, invoice it, and void an invoice in that order. One `@example` always runs that path, plus a payment, deposit, return credit, write-off, month close, and stock work.

## 3. Proof it catches bugs
Before merging, two bugs were planted in a copy of the code and the test failed on each:
1. The order profit replay treating void invoices as open: "Profit replay allocates 2 to invoice line 1, the matching 0".
2. Write-off credit notes not recognized in sales by customer: "Sales by customer shows 0.00 written off, bad debt moved 15.00".

## 4. Out of scope
- No app changes. A failure found by this test is fixed in the code it points to, in its own task, not by loosening the test.
- Scale and speed (not selected).
