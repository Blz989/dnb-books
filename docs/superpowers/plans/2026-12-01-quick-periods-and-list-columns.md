# Quick periods, sortable list columns, and column choices: plan

Spec: `docs/superpowers/specs/2026-12-01-quick-periods-and-list-columns-design.md`.
PR title: "Quick periods on reports and lists, sortable columns, and column choices"

## Global Constraints
- No new dependencies. The JavaScript is one small static file, no framework.
- Existing tests pass untouched. Default columns and default sort match today's lists.
- Messages match the spec exactly.
- Screenshots from a throwaway demo database; never the real `data/` database.

## Review Focus
- Sorting is server-side across all pages, never only the page on screen.
- Sort keys come only from a list's column registry (no user text reaches `order_by`).
- Period presets: month ends, quarter edges, January (last month is December of last year), Sunday weeks.
- Querystrings are URL-encoded (today's hand-built ones are not).

## Task 1: Period presets
Interfaces:
```python
# core/periods.py
RANGE_CHOICES: list[tuple[str, str]]      # spec 1.1, custom last
AS_OF_CHOICES: list[tuple[str, str]]      # spec 1.2
def range_for(period: str, today: date) -> tuple[date, date] | None   # None for custom/unknown/all
def as_of_for(period: str, today: date) -> date | None
def match_range(start, end, today) -> str  # preset that equals the dates, else "custom"
class RangePeriodMixin                     # adds `period`; fills start/end (or from/to) from a preset
class AsOfPeriodMixin
```
- [x] `core/periods.py` and tests `tests/test_periods.py` (every preset on several dates, Jan, Mar 31, Dec 31, Sunday, Saturday).
- [x] Mixins on `RangeForm`, `AsOfForm`, `OpenInvoicesForm`, `OrderProfitabilityForm` (`from`/`to`), `RegisterFilterForm`.
- [x] `_filter_form.html` renders the Period field with `data-start`/`data-end`; `core/static/core/periods.js` fills dates and submits; editing a date sets Custom.
- [x] Screenshots: P&L with the dropdown open, balance sheet with As of presets, a report after "Last quarter".
- [x] Commit: `Quick periods on reports`

## Task 2: List framework
Interfaces:
```python
# core/models.py
class ListPreference: user, list_key, columns: JSON, sort, updated_at; unique(user, list_key)
# core/listing.py
@dataclass class Column: key, label, sort: str | None, num=False, default=True, always=False
@dataclass class ListSpec: key, columns, default_sort, sort_keys: dict[str, Expression] = {}
class Table:                       # built by a view
    def __init__(self, request, spec, queryset, *, page_size=50, py_sort=None)
    columns, visible, show: dict[str, bool], sort, page, querystring, sort_url(col)
def period_filter(request, queryset, field="date") -> tuple[queryset, context]
# core/list_views.py
def save_columns(request, key)     # POST; "Columns saved." / "Columns reset to default."
```
- [x] Model and migration. Column picker view, URL `/lists/<key>/columns/`.
- [x] Includes: `core/_list_head.html` (sortable headings), `core/_list_columns.html` (picker), `core/_list_foot.html` (paging with encoded querystring), `core/_period_filter.html`.
- [x] Tests `tests/test_listing.py`: sort parse and fallback, hidden sort column, saved sort, always column, unknown keys, other user's prefs, querystring encoding, period filter.
- [x] Commit: `Sortable list columns and saved column choices`

## Task 3: Sales lists
- [ ] Invoices, sales orders, customer payments, credit notes, deposits: registry, SQL sort keys, period, templates.
- [ ] Tests `tests/test_list_screens.py`: each list sorts across pages, adds and hides a column, period filter.
- [ ] Screenshots: invoices sorted by balance, the picker open, an added column, sales orders with a period.
- [ ] Commit: `Sales lists: sort, columns, and period`

## Task 4: Purchasing lists and contacts
- [ ] Bills, purchase orders, vendor payments, vendor credits, vendors, customers.
- [ ] Tests in `tests/test_list_screens.py`.
- [ ] Screenshots: bills with added columns, vendors sorted by balance.
- [ ] Commit: `Purchasing and contact lists: sort, columns, and period`

## Task 5: Items, journal entries, adjustments, transfers
- [ ] Items (Python sort for On hand and Value, which are already computed for every item), journal entries, inventory adjustments, transfers.
- [ ] Tests in `tests/test_list_screens.py`.
- [ ] Screenshots: items sorted by value, journal entries with Last month.
- [ ] Commit: `Item, journal, adjustment, and transfer lists: sort, columns, and period`

## Task 6: Docs and PR
- [ ] README rows and Status line. CLAUDE.md Source of truth.
- [ ] Full `uv run pytest -q`.
- [ ] Commit: `Docs: quick periods and list columns`; open the PR.
