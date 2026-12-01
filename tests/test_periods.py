from datetime import date

import pytest

from core import periods
from core.periods import as_of_for, match_range, range_for

D = date


@pytest.mark.parametrize("today,period,expected", [
    (D(2026, 12, 1), "today", (D(2026, 12, 1), D(2026, 12, 1))),
    (D(2026, 1, 1), "yesterday", (D(2025, 12, 31), D(2025, 12, 31))),
    # 2026-12-01 is a Tuesday; weeks run Sunday to Saturday.
    (D(2026, 12, 1), "this_week", (D(2026, 11, 29), D(2026, 12, 5))),
    (D(2026, 12, 1), "last_week", (D(2026, 11, 22), D(2026, 11, 28))),
    (D(2026, 11, 29), "this_week", (D(2026, 11, 29), D(2026, 12, 5))),  # a Sunday starts its own week
    (D(2026, 12, 5), "this_week", (D(2026, 11, 29), D(2026, 12, 5))),   # a Saturday ends it
    (D(2026, 2, 14), "this_month", (D(2026, 2, 1), D(2026, 2, 28))),
    (D(2028, 2, 14), "this_month", (D(2028, 2, 1), D(2028, 2, 29))),
    (D(2026, 12, 31), "this_month", (D(2026, 12, 1), D(2026, 12, 31))),
    (D(2026, 1, 15), "last_month", (D(2025, 12, 1), D(2025, 12, 31))),
    (D(2026, 3, 31), "last_month", (D(2026, 2, 1), D(2026, 2, 28))),
    (D(2026, 3, 31), "this_quarter", (D(2026, 1, 1), D(2026, 3, 31))),
    (D(2026, 4, 1), "this_quarter", (D(2026, 4, 1), D(2026, 6, 30))),
    (D(2026, 12, 1), "this_quarter", (D(2026, 10, 1), D(2026, 12, 31))),
    (D(2026, 2, 10), "last_quarter", (D(2025, 10, 1), D(2025, 12, 31))),
    (D(2026, 8, 10), "last_quarter", (D(2026, 4, 1), D(2026, 6, 30))),
    (D(2026, 12, 1), "this_year", (D(2026, 1, 1), D(2026, 12, 31))),
    (D(2026, 12, 1), "year_to_date", (D(2026, 1, 1), D(2026, 12, 1))),
    (D(2026, 12, 1), "last_year", (D(2025, 1, 1), D(2025, 12, 31))),
])
def test_range_presets(today, period, expected):
    assert range_for(period, today) == expected


@pytest.mark.parametrize("period", ["custom", "all", "", "nonsense"])
def test_no_dates_for_custom_or_unknown(period):
    assert range_for(period, D(2026, 12, 1)) is None


@pytest.mark.parametrize("today,period,expected", [
    (D(2026, 12, 1), "today", D(2026, 12, 1)),
    (D(2026, 1, 10), "end_of_last_month", D(2025, 12, 31)),
    (D(2026, 3, 31), "end_of_last_month", D(2026, 2, 28)),
    (D(2026, 4, 1), "end_of_last_quarter", D(2026, 3, 31)),
    (D(2026, 2, 1), "end_of_last_quarter", D(2025, 12, 31)),
    (D(2026, 12, 1), "end_of_last_year", D(2025, 12, 31)),
])
def test_as_of_presets(today, period, expected):
    assert as_of_for(period, today) == expected


def test_match_range_prefers_first_preset_listed():
    today = D(2026, 12, 1)
    assert match_range(D(2026, 1, 1), today, today) == "year_to_date"
    assert match_range(D(2026, 11, 1), D(2026, 11, 30), today) == "last_month"
    assert match_range(D(2026, 11, 2), D(2026, 11, 30), today) == "custom"
    # On Dec 1 "this month" and "today" differ; the first equal preset wins.
    assert match_range(today, today, today) == "today"


def test_every_preset_has_a_label():
    values = [v for v, _ in periods.RANGE_CHOICES]
    assert values[-1] == "custom" and len(values) == len(set(values)) == 12
    assert [v for v, _ in periods.LIST_CHOICES][0] == "all"


# ---- forms ----

@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr(periods, "_today", lambda: D(2026, 12, 1))
    return D(2026, 12, 1)


def test_range_form_preset_overrides_dates(today):
    from ledger.forms import RangeForm

    form = RangeForm({"period": "last_quarter", "start": "2020-01-01", "end": "2020-01-02"})
    assert form.is_valid()
    assert (form.cleaned_data["start"], form.cleaned_data["end"]) == (D(2026, 7, 1), D(2026, 9, 30))
    assert list(form.fields)[:3] == ["period", "start", "end"]


def test_range_form_detects_preset_from_dates(today):
    from ledger.forms import RangeForm

    form = RangeForm({"start": "2026-01-01", "end": "2026-12-01"})
    assert form.is_valid() and form["period"].value() == "year_to_date"
    form = RangeForm({"start": "2026-01-05", "end": "2026-12-01"})
    assert form.is_valid() and form["period"].value() == "custom"


def test_custom_keeps_typed_dates(today):
    from ledger.forms import RangeForm

    form = RangeForm({"period": "custom", "start": "2026-11-01", "end": "2026-11-30"})
    assert form.is_valid() and form.cleaned_data["start"] == D(2026, 11, 1) and form["period"].value() == "custom"


def test_unknown_period_is_custom(today):
    from ledger.forms import RangeForm

    form = RangeForm({"period": "fortnight", "start": "2026-11-03", "end": "2026-11-30"})
    assert form.is_valid() and form["period"].value() == "custom"


def test_options_carry_dates(today):
    from ledger.forms import RangeForm

    html = str(RangeForm({"start": "2026-01-01", "end": "2026-12-01"})["period"])
    assert 'value="last_month" data-start="2026-11-01" data-end="2026-11-30"' in html
    assert 'value="year_to_date" selected data-start="2026-01-01" data-end="2026-12-01"' in html
    assert 'data-period="start end"' in html


def test_as_of_form(today):
    from ledger.forms import AsOfForm

    form = AsOfForm({"period": "end_of_last_year", "as_of": "2026-12-01"})
    assert form.is_valid() and form.cleaned_data["as_of"] == D(2025, 12, 31)
    assert AsOfForm({"as_of": "2026-12-01"})["period"].value() == "today"
    assert AsOfForm({"as_of": "2026-06-30"})["period"].value() == "custom"


def test_general_ledger_keeps_account_first(today):
    from ledger.forms import GeneralLedgerForm

    assert list(GeneralLedgerForm({}).fields)[:2] == ["account", "period"]
