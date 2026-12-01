"""Quick periods (This month, Last quarter, ...) for report and list date filters.

The fiscal year is the calendar year. Weeks run Sunday to Saturday. A preset in the URL is worked out again from
today each time, so a bookmarked "Last month" always means last month.
"""
from datetime import date, timedelta

from django import forms

CUSTOM = "custom"
ALL = "all"

RANGE_CHOICES = [
    ("today", "Today"),
    ("yesterday", "Yesterday"),
    ("this_week", "This week"),
    ("last_week", "Last week"),
    ("this_month", "This month"),
    ("last_month", "Last month"),
    ("this_quarter", "This quarter"),
    ("last_quarter", "Last quarter"),
    ("this_year", "This year"),
    ("year_to_date", "Year to date"),
    ("last_year", "Last year"),
    (CUSTOM, "Custom"),
]
LIST_CHOICES = [(ALL, "All dates"), *RANGE_CHOICES]
AS_OF_CHOICES = [
    ("today", "Today"),
    ("end_of_last_month", "End of last month"),
    ("end_of_last_quarter", "End of last quarter"),
    ("end_of_last_year", "End of last year"),
    (CUSTOM, "Custom"),
]


def _month_end(year: int, month: int) -> date:
    first_next = date(year + month // 12, month % 12 + 1, 1)
    return first_next - timedelta(days=1)


def _quarter_start(d: date) -> date:
    return date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


def _week_start(d: date) -> date:
    return d - timedelta(days=(d.weekday() + 1) % 7)  # weekday(): Monday 0 ... Sunday 6


def range_for(period: str, today: date) -> tuple[date, date] | None:
    """The From and To dates of a range preset, or None for custom, all dates, or an unknown value."""
    if period == "today":
        return today, today
    if period == "yesterday":
        d = today - timedelta(days=1)
        return d, d
    if period in ("this_week", "last_week"):
        start = _week_start(today) - timedelta(days=7 if period == "last_week" else 0)
        return start, start + timedelta(days=6)
    if period == "this_month":
        return today.replace(day=1), _month_end(today.year, today.month)
    if period == "last_month":
        end = today.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end
    if period in ("this_quarter", "last_quarter"):
        start = _quarter_start(today)
        if period == "last_quarter":
            start = _quarter_start(start - timedelta(days=1))
        return start, _month_end(start.year, start.month + 2)
    if period == "this_year":
        return date(today.year, 1, 1), date(today.year, 12, 31)
    if period == "year_to_date":
        return date(today.year, 1, 1), today
    if period == "last_year":
        return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
    return None


def as_of_for(period: str, today: date) -> date | None:
    if period == "today":
        return today
    if period == "end_of_last_month":
        return today.replace(day=1) - timedelta(days=1)
    if period == "end_of_last_quarter":
        return _quarter_start(today) - timedelta(days=1)
    if period == "end_of_last_year":
        return date(today.year - 1, 12, 31)
    return None


def match_range(start, end, today: date) -> str:
    """The preset whose dates equal start and end, else custom."""
    for value, _ in RANGE_CHOICES:
        if value != CUSTOM and range_for(value, today) == (start, end):
            return value
    return CUSTOM


def match_as_of(as_of, today: date) -> str:
    for value, _ in AS_OF_CHOICES:
        if value != CUSTOM and as_of_for(value, today) == as_of:
            return value
    return CUSTOM


def _today():
    from django.utils import timezone

    return timezone.localdate()


def _iso(d):
    return d.isoformat() if d else ""


class PeriodSelect(forms.Select):
    """Each preset option carries its dates, so the page can fill From and To before submitting."""

    def __init__(self, dates: dict, attrs=None, choices=()):
        super().__init__(attrs, choices)
        self.dates = dates

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        for key, d in zip(("data-start", "data-end"), self.dates.get(value, ())):
            option["attrs"][key] = _iso(d)
        return option


def _set_period_field(form, choices, dates, names):
    """Put the Period dropdown just before the first date field (or first, when the dates come later)."""
    attrs = {"data-period": " ".join(names)}
    field = forms.ChoiceField(label="Period", choices=choices, required=False,
                              widget=PeriodSelect(dates, attrs=attrs, choices=choices))
    fields = {}
    for name, f in form.fields.items():
        if name == names[0]:
            fields["period"] = field
        fields[name] = f
    form.fields = fields if "period" in fields else {"period": field, **form.fields}


class RangePeriodMixin:
    """Adds a Period dropdown to a form with From and To; a preset fills the dates before validation."""

    period_names = ("start", "end")
    period_choices = RANGE_CHOICES

    def __init__(self, data=None, *args, **kwargs):
        today = _today()
        if data is not None:
            data = data.copy() if hasattr(data, "copy") else dict(data)
            period = data.get("period", "")
            dates = range_for(period, today)
            if dates:
                data[self.period_names[0]], data[self.period_names[1]] = (d.isoformat() for d in dates)
            elif period == ALL and (ALL, "All dates") in self.period_choices:
                data[self.period_names[0]] = data[self.period_names[1]] = ""
            elif period != CUSTOM:
                data["period"] = self._detect(data, today)
        super().__init__(data, *args, **kwargs)
        presets = {v: range_for(v, today) for v, _ in RANGE_CHOICES}
        _set_period_field(self, self.period_choices, {k: v for k, v in presets.items() if v}, self.period_names)

    def _detect(self, data, today):
        raw = [str(data.get(n, "") or "") for n in self.period_names]
        if not any(raw) and (ALL, "All dates") in self.period_choices:
            return ALL
        try:
            start, end = (date.fromisoformat(r) for r in raw)
        except ValueError:
            return CUSTOM
        return match_range(start, end, today)


class AsOfPeriodMixin:
    period_names = ("as_of",)

    def __init__(self, data=None, *args, **kwargs):
        today = _today()
        if data is not None:
            period = data.get("period", "")
            as_of = as_of_for(period, today)
            data = data.copy() if hasattr(data, "copy") else dict(data)
            if as_of:
                data["as_of"] = as_of.isoformat()
            elif period != CUSTOM:
                try:
                    data["period"] = match_as_of(date.fromisoformat(str(data.get("as_of", ""))), today)
                except ValueError:
                    data["period"] = CUSTOM
        super().__init__(data, *args, **kwargs)
        presets = {v: as_of_for(v, today) for v, _ in AS_OF_CHOICES}
        _set_period_field(self, AS_OF_CHOICES, {k: (v,) for k, v in presets.items() if v}, self.period_names)
