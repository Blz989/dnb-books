# Posting review fixes: plan

Spec: `docs/superpowers/specs/2026-12-05-posting-rules-review.md`, section 4.
PR title: "Posting review fixes: drop-ship reminder, ledger source links, return wording"

## Global Constraints
- No change to posting rules, posted entries, or amounts.
- Messages match spec section 4 exactly.
- Reports still read posted ledger lines; the reminder reads documents on purpose (it is a to-do, not a figure).
- No new dependencies.

## Review Focus
- The reminder never blocks a close and never changes "Ready to close".
- Source links: a manual stock adjustment still reads "Stock movement"; no extra query per general ledger line.

## Task 1: Drop-ship reminder on Month close
Interfaces:
```python
# sales/reports.py
def drop_ship_unbilled_by_month() -> dict[tuple[int, int], tuple[int, Decimal]]  # (year, month) -> (lines, sales total)
def drop_ship_reminder(year: int, month: int, counts) -> str  # "" when none
```
- [ ] Failing tests `tests/test_drop_ship_reminder.py`: count and total by invoice month; singular and plural text; billed lines, void invoices, and stock lines left out; the line shows on Month close with the report link for an ended open month; not on a closed month or the month in progress; a ready month still reads Ready to close; closing isn't blocked.
- [ ] Implement.
- [ ] Commit: `Remind about unbilled drop-ship lines on Month close`

## Task 2: Ledger source links for stock entries
Interfaces:
```python
# ledger/sources.py
def describe_many(entries) -> dict[int, dict | None]  # entry id -> {"label", "number", "url"}; batched
def describe(entry) -> dict | None                    # unchanged signature, uses describe_many
# ledger/reports.py
GLLine.source: dict | None   # new field, default None
```
- [ ] Failing tests `tests/test_ledger_sources.py`: an invoice's COGS entry names and links the invoice; a bill's receipt names the bill; a vendor return names the vendor credit; a void of a movement and a cost correction name the document; a manual adjustment stays "Stock movement"; the general ledger shows the Source column with the link; the general ledger's query count doesn't grow with the number of lines; CSV export unchanged in shape except a Source column.
- [ ] Implement.
- [ ] Commit: `Link stock entries to their documents in the ledger`

## Task 3: Vendor return wording
- [ ] Failing test in `tests/test_ledger_sources.py`: a vendor return's stock entry memo reads "Return to vendor {SKU}"; its void reads "Void of Return to vendor {SKU}: {reason}"; a bill receipt still reads "Receipt {SKU}".
- [ ] Implement.
- [ ] Commit: `Label vendor return stock entries Return to vendor`

## Task 4: Docs
- [ ] README: Month close reminder and GL Source column; CLAUDE.md entry.
- [ ] Commit: `Docs: posting review fixes`
