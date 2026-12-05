# Parallel-month check and cutover checklist: plan

Spec: `docs/superpowers/specs/2026-12-05-parallel-month-and-cutover-design.md`.
PR title: "Parallel-month check against Zoho and a cutover checklist"

## Global Constraints
- No new dependencies.
- Money is `Decimal`. Nothing in this plan writes to the ledger.
- DNB report figures come from posted ledger lines or the existing report functions (`ar_aging`, `ap_aging`, `inventory_valuation`), as the import tie-out does. The document check reads documents on purpose (spec 1.2), like the tie-out's document counts.
- The import tie-out's behavior and messages do not change; `tests/test_zoho_tieout.py` and `tests/test_import_zoho_command.py` pass untouched.
- Uploaded Zoho files are read from a temporary folder and deleted when the request ends.
- Admin only: every new view uses the existing admin check.
- Error messages match the spec exactly.
- Screenshots from a throwaway demo database; never the real `data/` database.

## Review Focus
- Document pairing: each document used once; pass order; bills by vendor invoice number; void and deleted documents left out on both sides.
- Report CSV reading: title rows, total rows, synonyms, remembered column choices.
- Trial balance and P&L reuse the tie-out rules, with dates generalized from a year to a range.
- Cutover check 3 needs a closed month; check 4 needs a drill in the last 35 days.

## Plan-level decisions (mechanical, within the spec)
- Code lives in `migration/` (it already owns Zoho reading and the tie-out): `migration/zoho_reports.py` (report CSV reading), `migration/parallel.py` (document check and report check), `migration/cutover.py` (the four checks and the steps), views in `migration/views.py`, URLs under `/books/parallel/` and `/books/cutover/` (the Accountant group's prefix) via `migration/urls.py` included from `ledger/books_urls.py`.
- The DNB accounts become the tie-out's account plan (`AccountPlan(name, number, type, subtype, is_active)`), so the tie-out's trial balance code is reused. Its missing-account note becomes a keyword argument with the old text as default.
- `_profit_and_loss` gains `start, end` (the yearly call passes Jan 1 to Dec 31).
- Inventory per SKU as of the month's last day comes from `items.reports.inventory_valuation(as_of)`.
- `DrillRun` lives in `backup/models.py`; `restore_drill()` saves one row per call.

## Task 1: Reading Zoho's report CSVs
Interfaces:
```python
# migration/zoho_reports.py
REPORTS: dict[str, ReportSpec]   # "trial_balance", "profit_and_loss", "ar_aging", "ap_aging", "inventory_summary", "inventory_valuation"
@dataclass class ReportSpec: label: str, columns: dict[str, tuple[str, ...]]   # role -> accepted names
class MissingColumns(Exception): file_name, missing: list[str] (roles), found: list[str]
def read_report(kind: str, data: bytes, file_name: str, chosen: dict[str, str] | None = None) -> list[dict[str, str]]
    # rows keyed by role ("account", "debit", ...); title rows and total rows skipped
def aging_total(rows) -> Decimal  # the "Total" row when present, else the sum
```
- [x] Failing tests `tests/test_parallel_reports.py`: title rows above the header, total rows skipped, synonyms and case, chosen columns, missing column message, aging total with and without a Total row, money with commas and parentheses.
- [x] Implement.
- [x] Commit: `Read Zoho report CSVs with title and total rows`

## Task 2: Document check
Interfaces:
```python
# migration/parallel.py
KINDS = ("invoices", "bills", "customer_payments", "vendor_payments", "credit_notes", "vendor_credits")
@dataclass class Doc: party: str, number: str, date: date, amount: Decimal, ref: str = "", url: str = ""
@dataclass class Pair: kind, zoho: Doc | None, dnb: Doc | None, result: str
    # "Match" | "Date differs" | "Amount differs" | "Only in Zoho" | "Only in DNB Books"
@dataclass class KindResult: kind, label, pairs: list[Pair]; zoho_count, zoho_total, dnb_count, dnb_total, difference, exceptions, matched
def zoho_docs(export, kind, start, end) -> list[Doc]
def dnb_docs(kind, start, end) -> list[Doc]
def pair(kind, zoho: list[Doc], dnb: list[Doc]) -> list[Pair]
def document_check(export, start, end) -> list[KindResult]
```
- [x] Failing tests `tests/test_parallel_docs.py`: exact match with different numbers; date 3 days off; date 8 days off is two leftovers; amount differs; bill by vendor invoice number; one document never used twice; void and deleted left out on both sides; party name case and spaces; Zoho rows outside the month ignored; payments read Amount once per payment.
- [x] Implement.
- [x] Commit: `Pair Zoho and DNB documents for a month`

## Task 3: Report check
Interfaces:
```python
# migration/parallel.py
def report_check(month_start: date, month_end: date, reports: dict[str, list[dict] | None]) -> list[tieout.Check]
# migration/tieout.py (unchanged behavior)
def _trial_balance(rows, plan, as_of, missing_note="Not in the account map")
def _profit_and_loss(rows, plan, year=None, *, start=None, end=None)
```
- [x] Failing tests in `tests/test_parallel_reports.py`: trial balance as of month end matches and differs; account not in DNB; P&L for the month only; A/R and A/P totals; inventory quantity and value as of month end; a missing report is Not provided.
- [x] Implement; `tests/test_zoho_tieout.py` passes untouched.
- [x] Commit: `Compare Zoho's month-end reports with the books`

## Task 4: Parallel month check screens
Interfaces:
```python
# migration/models.py
class ParallelCheck(models.Model): month: DateField (first day), run_at, run_by FK User, status ("passed"|"differences"|"incomplete"), result: JSONField
# (No stored PDF file: Download PDF renders the saved result through core.report_pdf.pdf_export.)
class ReportColumns(models.Model): report: CharField unique, columns: JSONField   # role -> column chosen
# migration/views.py
parallel_list (GET), parallel_new (GET form, POST run), parallel_detail (GET), parallel_pdf (GET)
```
- [x] Failing tests `tests/test_parallel_views.py`: admin only; month not ended refused; not a zip refused; missing column shows the message and dropdowns, and the choice is remembered; a full run saves the check and opens it; passed / differences / incomplete; list newest first; PDF downloads; uploaded files are not kept.
- [x] Implement views, templates, PDF, sidebar link "Parallel month check" under Accountant.
- [x] Screenshots: empty list, form, missing-column error, a result with differences, a passed result, PDF.
- [x] Commit: `Parallel month check screens`

## Task 5: Restore drill record
Interfaces:
```python
# backup/models.py
class DrillRun(models.Model): ran_at, passed: bool, backup_file, message
```
- [ ] Failing tests in `tests/test_restore.py` style, new file `tests/test_drill_record.py`: a passed drill saves a row; a failed one too; the command still exits non-zero on failure.
- [ ] Implement.
- [ ] Commit: `Keep every restore drill result`

## Task 6: Cutover checklist
Interfaces:
```python
# migration/models.py
class CutoverStep(models.Model): key: CharField unique, done: bool, done_by FK User null, done_at null, note: TextField, untick_reason: TextField
# migration/cutover.py
STEPS: list[tuple[str, str]]          # (key, label), spec 3.2 order
@dataclass class CheckStatus: number, label, state ("passed"|"not_yet"|"failed"), detail, when, url
def checks() -> list[CheckStatus]
def steps() -> list[StepRow]
def banner() -> str
```
- [ ] Failing tests `tests/test_cutover.py`: each check's passed, not yet, and failed states (import dry run doesn't count; check 3 needs a closed month; drill older than 35 days is not yet); tick saves who and when; untick needs a reason; banner text both ways; admin only.
- [ ] Implement view, template, sidebar link "Cutover".
- [ ] Screenshots: checklist not ready, checklist ready, untick form.
- [ ] Commit: `Cutover checklist`

## Task 7: Docs
- [ ] README: Parallel month check and Cutover rows in Everyday screens, a paragraph under Catch-up after the import, Status line.
- [ ] CLAUDE.md: add the spec and plan to Source of truth.
- [ ] Full `uv run pytest -q` before the PR.
- [ ] Commit: `Docs: parallel month check and cutover checklist`
