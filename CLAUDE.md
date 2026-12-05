# DNB Books

Self-hosted replacement for Zoho Books and Zoho Inventory for a small business. Django + SQLite, runs in Docker on one Linux server, a few users on the office network. The owner directs the work and is not a developer; Claude writes and maintains the code.

## Source of truth

- **System spec:** `docs/superpowers/specs/2026-10-27-zoho-replacement-design.md` (whole system, approved).
- **Current spec:** `docs/superpowers/specs/2026-11-04-reports-and-bank-page-design.md` (sidebar width, FIFO lot tracking, unpaid invoices, bank account page; in review).
- **Current plan:** `docs/superpowers/plans/2026-11-04-reports-and-bank-page.md`.
- **Invoice layouts:** spec `docs/superpowers/specs/2026-11-12-invoice-layouts-design.md`, plan `docs/superpowers/plans/2026-11-12-invoice-layouts.md` (Classic and Modern invoice PDFs chosen in Settings, expected delivery date on sales orders; in review). The Modern template `sales/templates/sales/invoice_pdf_modern.html` is its own visual reference.
- **Visual references:** `docs/design/items-mockup.html` ("Ledger paper"; open with `?t=light` or `?t=dark`; all screens match it) `docs/design/invoice-mockup.html` (invoice PDF), and `docs/design/check-mockup.html` (printed check).
- **Adjustments:** spec `docs/superpowers/specs/2026-11-19-document-adjustments-design.md`, plan `docs/superpowers/plans/2026-11-19-document-adjustments.md` (one signed Adjustment on bills and invoices; bill adjustments spread into drop-ship order cost; in review).
- **Manual backup with progress:** spec `docs/superpowers/specs/2026-11-24-manual-backup-progress-design.md`, plan `docs/superpowers/plans/2026-11-24-manual-backup-progress.md` (Back up now button, progress bar, step timings, slow-upload help; in review).
- **Books gaps:** spec `docs/superpowers/specs/2026-11-28-books-gaps-design.md`, plan `docs/superpowers/plans/2026-11-28-books-gaps.md` (attachments, sales and purchase reports, recurring bills and journal entries, cash flow statement, bad debt write-off; in review).
- **Claude tools and packing slips:** spec `docs/superpowers/specs/2026-11-28-claude-tools-and-packing-slips-design.md`, plan `docs/superpowers/plans/2026-11-28-claude-tools-and-packing-slips.md` (in review).
- **Upload links from Claude and kept removals (ported from PR #45):** spec `docs/superpowers/specs/2026-12-01-attachment-links-port-design.md`, plan `docs/superpowers/plans/2026-12-01-attachment-links-port.md` (in review). PR #45's own spec `2026-11-08-attachments-design.md` is the source for the ported rules and messages; the rest of #45 was dropped.
- **Quick periods and list columns:** spec `docs/superpowers/specs/2026-12-01-quick-periods-and-list-columns-design.md`, plan `docs/superpowers/plans/2026-12-01-quick-periods-and-list-columns.md` (Period presets on reports and lists, server-side column sorting, per-user column choices; in review). New list screens use `core.listing` (a ListSpec, a Table, and the `core/_list_*.html` includes).
- **UX audit fixes:** spec `docs/superpowers/specs/2026-12-02-ux-audit-fixes-design.md`, plan `docs/superpowers/plans/2026-12-02-ux-audit-fixes.md` (in review). Screens show dates as 2026-11-27; printed documents keep their own formats. Dropdown empty choices come from `core/templates/django/forms/widgets/select_option.html`.
- **UX audit pass 3:** spec `docs/superpowers/specs/2026-12-03-ux-audit-3-design.md`, plan `docs/superpowers/plans/2026-12-03-ux-audit-3.md` (phone line cards, red final void, sales order totals, true statuses, one button order, vendor payments link, CSV beside PDF, status filters; in review).
- **Parallel month check and cutover checklist:** spec `docs/superpowers/specs/2026-12-05-parallel-month-and-cutover-design.md`, plan `docs/superpowers/plans/2026-12-05-parallel-month-and-cutover.md` (Zoho's backup and month-end reports compared with the books for one month; the four cutover checks and steps on one screen; in review).
- **Cross-module stress test:** spec `docs/superpowers/specs/2026-12-05-books-stress-test-design.md`, plan `docs/superpowers/plans/2026-12-05-books-stress-test.md` (random mixed operations with every tie-out checked; test-only; in review). The test database is one file, so never run two pytest commands at once.
- **New customer or vendor from a document form:** spec `docs/superpowers/specs/2026-12-03-new-contact-from-form-design.md`, plan `docs/superpowers/plans/2026-12-05-new-contact-from-form.md` (a dialog on the six document forms using `QuickCustomerForm` and `QuickVendorForm`; in review).
- **Staff manual:** spec `docs/superpowers/specs/2026-12-05-staff-manual-design.md`, plan `docs/superpowers/plans/2026-12-05-staff-manual.md` ("Using DNB Books": text in `core/templates/manual/manual.html`, screens from `scripts/manual_shots.mjs`, built by `scripts/build_manual.sh`; in review). When a screen the manual shows changes, update its steps and rebuild.
- **Posting rules review:** findings and the owner's choices in `docs/superpowers/specs/2026-12-05-posting-rules-review.md`; fixes in plan `docs/superpowers/plans/2026-12-05-posting-review-fixes.md` (drop-ship reminder on Month close, stock entries linked to their documents via `ledger.sources.describe_many`, Return to vendor wording; in review).
- **Sign-in limits and secure cookies:** spec `docs/superpowers/specs/2026-12-05-sign-in-hardening-design.md`, plan `docs/superpowers/plans/2026-12-05-sign-in-hardening.md` (in review). Office HTTP sign-in must keep working: never set `SESSION_COOKIE_SECURE` or `SECURE_SSL_REDIRECT` globally.
- **Before starting new work:** list open PRs and read any that touch the same area.
- **Done:** Phases 1 to 5a (specs and plans in `docs/superpowers/`, merged), Docker deployment, Order profitability and handling, Phase 5b (Zoho migration and catch-up), shared drop-ship POs.

Read the specs and the current plan before starting. The plan's Global Constraints, Review Focus, and per-task Interfaces blocks are binding. If the plan and spec conflict, or a plan step cannot work as written, stop and ask the owner rather than improvising a different design. Small mechanical fixes to the plan (a wrong import path, a typo in a test) are fine; note them in the PR.

## How to execute the current plan

1. Work on a new branch from `main` named after the work.
2. Execute the plan task by task in the session itself. Do not use the superpowers plugin or its skills; it was removed on purpose. (The `docs/superpowers/` folder name is only where specs and plans are kept.) Follow TDD as each task's steps describe: failing test, confirm it fails, implement, confirm it passes, commit. While working, run only the tests relevant to the change (the new tests and the existing test files for the screens and modules touched), not the full suite.
3. One commit per task at minimum, using the commit message given in the task.
4. Tick the plan's checkboxes (`- [ ]` to `- [x]`) as steps complete, and commit that with the task.
5. Use the finance skills where the plan names them (`finance:journal-entry`, `finance:financial-statements`, `finance:reconciliation`). Record findings in that task's commit body.
6. Keep `README.md` current, including the "Status" line once the PR is ready. Do not remove the overview, roadmap, or cutover criteria.
7. When all tasks pass, open a PR into `main` with the title the plan gives. The PR body must not be empty: it lists each task with its status, the output of one full `uv run pytest -q` run made just before opening the PR, any deviations from the plan and why, every screenshot set sent, and any manual checks the owner must do on the server.

## Standing rule: send screenshots of anything the owner will see

The owner aligns on the work visually. Whenever a session builds or changes a screen, report, PDF, or printed output:

1. Run the app against a throwaway demo database with realistic sample data (never the real `data/` database), using the pre-installed Playwright Chromium (`require('playwright')` in Node, no install needed).
2. Capture full-page screenshots of every new or changed screen, including error states and empty states that the change touches. For printed output (checks, invoices), screenshot the rendered PDF.
3. Send them to the owner with the `SendUserFile` tool as each task that changes the UI is completed, not batched at the end, with a one-line caption saying what each shows.
4. List the screens sent in the PR description. Do not commit screenshots to the repo.

If `SendUserFile` is not available in the session, save the screenshots under the session's scratchpad and say so in the PR so the owner can ask for them.

## Commands

```bash
uv sync                          # install deps (the SessionStart hook does this automatically once pyproject.toml exists)
uv run pytest -q                 # full test suite
uv run pytest tests/test_x.py -v # one file
uv run python manage.py migrate
uv run python manage.py serve    # start the app (waitress) on 0.0.0.0:8000
docker compose up -d --build     # production-like run (app + scheduler); see README
```

## Non-negotiable rules

- **Money is `Decimal`, never `float`.** Ledger amounts are `DecimalField(max_digits=14, decimal_places=2)`.
- **All ledger writes go through `ledger/posting.py`** (`post_entry`, `post_draft`, `void_entry`). No other code creates posted entries or lines.
- **Posted entries are immutable.** Corrections are voids (reversing entries). Do not weaken the model guards or the SQLite triggers to make a test pass.
- **Reports read only from posted ledger lines** (`JournalLine.objects.in_ledger()`), never from documents.
- **Never skip, xfail, or delete a failing test** to get green. Fix the code or ask.
- Error messages shown to users are plain language and match the exact strings in the plan.
- Do not add features listed as out of scope in the spec (multi-currency, sales tax, warehouses, emailing, etc.) or anything from later phases.
- No secrets in the repo. `.env` is gitignored; `.env.example` holds placeholders only.

## Conventions

- Python 3.12+, Django 5.2 LTS. Keep dependencies to the list in the plan's Tech Stack; ask before adding any other.
- One Django app per module (`core`, `ledger`, `backup`, `items`, `contacts`, `sales`, `purchasing`, `banking`, `handling`, `migration`). Keep files focused; split a file when it grows past one clear responsibility.
- Tests live in `tests/`, pytest style, one file per task area as the plan names them.
- American English (-ize spellings) in code, UI text, and docs.
- UI text is plain and short. No marketing tone.
- Comments only where the code does something non-obvious (accounting rules, trigger behavior).

## Later phases (not now)

None planned after Phase 5b. The owner's real Zoho export is never committed; dry runs against it happen in the owner's Claude session.
