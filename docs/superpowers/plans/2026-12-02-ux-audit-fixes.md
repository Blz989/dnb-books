# UX audit fixes: plan

Spec: `docs/superpowers/specs/2026-12-02-ux-audit-fixes-design.md`.
PR title: "UX audit fixes"

## Global Constraints
- No new dependencies, no new features, no model changes.
- Existing tests pass. Where a test pins old behavior the spec changes on purpose (the sidebar's storage key), update that test and say so in the PR.
- Screenshots from a throwaway demo database; never the real `data/` database.

## Review Focus
- Totals are display only; posting code is untouched.
- Item lookup on sales lines keeps every old input working (a bare SKU still resolves).
- The dropdown override changes only the empty choice's text.

## Task 1: Sidebar (finding 1)
- [x] Groups closed except the current one; remember opened groups; tighter links.
- [x] Test in `tests/test_ux_fixes.py`; update `test_sidebar_groups_collapse` for the new key.
- [x] Screenshot at 1366 × 768.
- [x] Commit: `Sidebar: open only the current group`

## Task 2: Entry forms (findings 2, 6, 7)
- [x] `items.sku.resolve_item` shared by bills and sales lines; search results carry the sale price.
- [x] Sales line tables use the item picker; picker fills the price.
- [x] `core/static/core/doc_total.js`: Amount column and Subtotal, Adjustment, Total footer on the four forms.
- [x] Dropdown empty-choice labels via an override of Django's option template.
- [x] Tests; screenshots of the four forms with lines filled.
- [x] Commit: `Entry forms: totals, one item picker, clear dropdown placeholders`

## Task 3: Bank inbox (finding 3)
- [x] One primary button per row, More menu, "% match", top Confirm ticked rows, phone cards.
- [x] Tests; screenshots desktop and phone.
- [x] Commit: `Bank inbox: one clear action per row`

## Task 4: Document pages (findings 4, 15)
- [x] Danger style and order for Void and Delete; primary next step; hide paid actions; one-line empty sections.
- [x] Tests; screenshots of a paid invoice, an open invoice, an open bill.
- [x] Commit: `Document pages: clear next step, red Void, no empty tables`

## Task 5: Reports page (finding 5)
- [x] Full-width grouped list with search; tiles kept.
- [x] Tests; screenshot.
- [x] Commit: `Reports page: every report in view`

## Task 6: Phone, labels, contrast, dates, home, pay bills (findings 8 to 14)
- [x] Phone header CSS; tap targets; theme switch contrast; line input labels.
- [x] Screen dates to Y-m-d (not PDFs, not the home greeting).
- [x] Home without duplicate banners.
- [x] Pay bills: plain Show bills; Paid from defaults to the last account used.
- [x] Tests; screenshots; rerun the audit crawl and accessibility scan and compare.
- [x] Commit: `Polish: phone headers, labels, contrast, one date format, home, pay bills`

## Task 7: Docs and PR
- [x] README status line; CLAUDE.md source of truth.
- [x] Full `uv run pytest -q`.
- [x] Commit: `Docs: UX audit fixes`; open the PR.

## Task 9: Pass 2 workflows (findings 1, 2, 3, 5, 12)
- [x] Payment credit question (rolled-back check), Amount first, customer auto-loads.
- [x] Unsaved-section guard on settings pages (`core/static/core/unsaved.js`).
- [x] Month close readiness and In progress.
- [x] Form error summary and outlines (`core/static/core/form_errors.js`).
- [x] Tests; screenshots.
- [x] Commit: `Pass 2 workflows: payment credit question, settings guard, month close readiness, error summary`

## Task 10: Pass 2 tables and wording (findings 4, 6 to 11, 13, 14)
- [ ] One-line dates, amounts, numbers in all tables; skip link; empty messages; Return to vendor; Never reconciled; labels; item message; Getting started; underlined links.
- [ ] Tests; screenshots.
- [ ] Commit: `Pass 2 tables and wording`

## Task 11: Full run and PR update
- [ ] One full `uv run pytest -q`; update the PR description.

