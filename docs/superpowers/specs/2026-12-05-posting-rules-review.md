# Posting rules review

Status: findings for the owner. Nothing here changes the app until the owner picks what to build.

Method: the `finance:journal-entry` review checklist (debits equal credits, right period, right accounts, clear memo, consistent treatment, reversals) applied to real entries. One of every document type was created in a throwaway test database and its journal entries were printed and read line by line. Closed-month cases and the cash-basis P&L were checked the same way. The cross-module stress test (`tests/test_books_stress.py`) covers the subledger-to-ledger reconciliations (the `finance:reconciliation` side) after random mixes of work.

## 1. Entries that are right

| Document | Entry | Notes |
|---|---|---|
| Invoice | Dr A/R, Cr Sales; stock lines also Dr COGS, Cr Inventory at FIFO or average cost | Same date as the invoice. |
| Customer payment | Check or cash: Dr Undeposited funds, Cr A/R. ACH: Dr Bank, Cr A/R | |
| Deposit | Dr Bank, Cr Undeposited funds | |
| Credit note | Dr Returns (income), Cr A/R | |
| Refund | Dr A/R, Cr Bank | Gives back an unapplied payment or credit. |
| Bad debt write-off | Dr Bad debt, Cr A/R, through a credit note applied to the invoice | Direct write-off method (see 2.6). Left out of the cash-basis P&L, which is right: that income was never counted. |
| Bill | Stock lines: Dr Inventory, Cr A/P. Expense lines and adjustment: Dr expense, Cr A/P | |
| Drop-ship bill | Dr COGS, Cr A/P | As the purchasing spec says. Timing: see 2.1. |
| Vendor payment | Dr A/P, Cr Bank, or Cr the card when paid by card | |
| Vendor return credit | Stock out at cost (Dr COGS, Cr Inventory), then Dr A/P, Cr COGS for the credit amount | Net effect: Inventory down at cost, A/P down by the credit, the difference in COGS. Standard purchase-return treatment. |
| Vendor allowance credit | Dr A/P, Cr the expense account | |
| Stock adjustment | Dr or Cr Inventory against Shrinkage, or the account chosen on the line | |
| Value adjustment | Dr Write-down, Cr Inventory (or the reverse) | |
| Cost correction | Dr or Cr COGS against Inventory, dated in an open month | A November void of an October receipt corrected the October sale's cost in November; October stayed closed. |
| Transfer, card payoff, loan payment | Dr destination, Cr source; loan payments split principal and interest | |
| Bank inbox entry | Bank side debited when money comes in | Plaid's sign is flipped once on import, so card purchases credit the card. |
| Recurring bill and journal entry | Same as a bill or a manual entry, on the scheduled date | |
| Handling bill | Dr Handling expense, Cr A/P, dated the period end | Negative periods become an allowance credit. |
| Edits | Old entry reversed and new entry posted, both on the document's date | Refused when that month is closed. |
| Voids | Reversing entry on the void date | A void in a closed month needs a date in an open month. |

Every entry balanced. Every edit and void left the original entry on record.

## 2. Findings

### 2.1 Drop-ship sales can sit in the books without their cost (recommend a fix)
A drop-ship line's cost posts when the vendor's bill is entered, not when the customer is invoiced. If the invoice is in November and the bill arrives in December, November shows the sale with no cost, and December shows the cost with no sale. The reverse happens when the bill comes first. Month close does not mention either case. The "Drop shipments awaiting bill" report lists the lines, but nothing points to it at close.

Options for the owner:
- (a) A non-blocking line on Month close: "{n} drop-ship lines invoiced in {month} have no vendor bill yet ({sale total} in sales)", linking to the report. Smallest change.
- (b) (a) plus an optional accrual: one button posts Dr COGS, Cr Accrued drop-ship costs at the PO cost for those lines, dated the month end, with an automatic reversal on the 1st. Gives true monthly margins; adds one liability account and a reversing entry each month.
- (c) Leave as is. Fine when bills arrive within the month.

### 2.2 Ledger lines from stock movements don't name their document (recommend a fix)
The COGS entry from an invoice, the inventory entry from a bill, and the stock-out entry from a vendor return show in the general ledger as "Stock movement 12" with the memo "Sale FIFO", with no link to the invoice or bill. An accountant tracing COGS to its invoice has to search. The movement already stores its document, so the general ledger and journal pages can show "Invoice INV-000123" with a link. Read-side only; no entries change.

### 2.3 A vendor return's stock-out memo says "Receipt" (recommend a fix)
Vendor returns are recorded as a negative receipt, so the memo reads "Receipt FIFO". It should read "Return to vendor FIFO". Memo text on new entries only; posted entries stay as they are.

### 2.4 Customer returns of stock don't restock (process note)
A credit note gives the money back but doesn't put the item back on the shelf. Today's way: the credit note, then a stock adjustment adding the quantity with the COGS account chosen on the line (not the default Shrinkage). This goes in the staff manual. A credit note with stock lines would be a feature of its own.

### 2.5 Cash-basis P&L (no change)
Write-offs, prepayments, and partial payments are handled as the cash-basis rules say.

### 2.6 Bad debt method (note for the accountant)
Write-offs use the direct write-off method (expense when written off). That is the usual method for a small business on a tax basis. Books under GAAP would need an allowance for doubtful accounts instead. Worth a word with the CPA; no change proposed.

## 3. Out of scope
No change to posting rules or posted entries comes from this review without the owner's choice. Fixes chosen get their own plan, tests, and screenshots.

## 4. Owner's choices (2026-12-05)
- 2.1: **(a) a reminder on Month close.** For each ended month that isn't closed, a line under Notes that doesn't block closing: "3 drop-ship lines invoiced in November 2026 have no vendor bill yet (1,250.00 in sales)." (singular: "1 drop-ship line invoiced in November 2026 has no vendor bill yet (125.00 in sales).") followed by a link "Drop shipments awaiting bill". Counts open invoices dated in that month whose drop-ship lines aren't fully billed (the same rule as the report). A month that is otherwise ready still reads "Ready to close".
- 2.2: **Link them.** Entries from stock movements (`items.movement`), their voids (`items.void`), and cost corrections (`items.cost_revision`) name and link the invoice, bill, or vendor credit behind them wherever the app names an entry's source (journal entries list and page, bank register, Claude's entry search), and the general ledger report gains a Source column with the same name and link. Manual stock adjustments and opening stock keep their current names. Display only; posted entries don't change. The general ledger resolves every line's source in a fixed number of queries.
- 2.3: **Fix the wording.** A receipt with a negative quantity (a vendor return) is labeled "Return to vendor", on new entries and on the void of one. Posted memos stay as they are.
