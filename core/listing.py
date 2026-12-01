"""Sortable columns and per-user column choices for list screens.

A list declares its columns once (a ListSpec). A view builds a Table from the request and a queryset; the Table sorts
the whole queryset (never just the page on screen), pages it, and says which columns the user shows. Sort keys come
only from the spec, so no text from the URL reaches order_by.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

from django import forms
from django.core.paginator import Paginator
from django.db.models import Case, DecimalField, F, Value, When
from django.db.models.functions import Lower

from .periods import LIST_CHOICES, RangePeriodMixin

REGISTRY: dict[str, "ListSpec"] = {}
ROW = "__row__"  # Column.sort: sorted in Python by a key the view passes (values already worked out for every row)


_MONEY = DecimalField(max_digits=14, decimal_places=2)


def unless_void(expr, value=Decimal("0")):
    """A balance-type sort key that is `value` (0, or None for blank) on void documents, as the screen shows them."""
    return Case(When(status="VOID", then=Value(value, output_field=_MONEY)), default=expr, output_field=_MONEY)


def text(path: str):
    """Case-insensitive sort on a text field (SQLite sorts capitals before lower case otherwise)."""
    return Lower(path)


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    sort: Any = None          # a field path, a query expression, or ROW
    num: bool = False
    default: bool = True
    always: bool = False      # the identifying column; can't be hidden

    @property
    def sortable(self) -> bool:
        return self.sort is not None


@dataclass
class ListSpec:
    key: str
    columns: list[Column]
    default_sort: str                    # "-date" or "name": a column key, "-" for descending
    tiebreak: tuple[str, ...] = ("-id",)
    by_key: dict[str, Column] = field(init=False)

    def __post_init__(self):
        self.by_key = {c.key: c for c in self.columns}
        REGISTRY[self.key] = self

    def defaults(self) -> list[str]:
        return [c.key for c in self.columns if c.default or c.always]

    def clean_columns(self, keys) -> list[str]:
        chosen = set(keys)
        return [c.key for c in self.columns if c.always or c.key in chosen]


def _preference(user, key):
    from .models import ListPreference

    if not getattr(user, "is_authenticated", False):
        return None
    return ListPreference.objects.filter(user=user, list_key=key).first()


def _save_sort(user, key, sort):
    from .models import ListPreference

    if getattr(user, "is_authenticated", False):
        ListPreference.objects.update_or_create(user=user, list_key=key, defaults={"sort": sort})


class Table:
    def __init__(self, request, spec: ListSpec, queryset, *, page_size: int = 50,
                 row_keys: dict[str, Callable[[Any], Any]] | None = None):
        self.request, self.spec, self.row_keys = request, spec, row_keys or {}
        pref = _preference(request.user, spec.key)
        self.visible = spec.clean_columns(pref.columns) if pref and pref.columns else spec.defaults()
        self.show = {c.key: c.key in self.visible for c in spec.columns}
        self.sort = self._resolve_sort(request.GET.get("sort", ""), pref)
        self.page = Paginator(self._ordered(queryset), page_size).get_page(request.GET.get("page"))

    # ---- sort ----

    def _valid(self, sort: str) -> bool:
        col = self.spec.by_key.get(sort.removeprefix("-"))
        return bool(col and col.sortable and self.show[col.key])

    def _resolve_sort(self, asked: str, pref) -> str:
        if asked and self._valid(asked):
            if not pref or pref.sort != asked:
                _save_sort(self.request.user, self.spec.key, asked)
            return asked
        if pref and pref.sort and self._valid(pref.sort):
            return pref.sort
        return self.spec.default_sort

    def _ordered(self, queryset):
        desc = self.sort.startswith("-")
        col = self.spec.by_key[self.sort.removeprefix("-")]
        if col.sort == ROW:
            key = self.row_keys[col.key]
            rows = list(queryset)
            # Tie-break by id (newest first), then the stable sort orders by the column.
            rows.sort(key=lambda o: o.pk, reverse=True)
            rows.sort(key=lambda o: _none_last(key(o), desc), reverse=desc)
            return rows
        expr = F(col.sort) if isinstance(col.sort, str) else col.sort
        queryset = queryset.alias(_sort=expr)
        order = F("_sort").desc(nulls_last=True) if desc else F("_sort").asc(nulls_last=True)
        return queryset.order_by(order, *self.spec.tiebreak)

    # ---- template helpers ----

    def _query(self, **changes) -> str:
        q = self.request.GET.copy()
        q.pop("page", None)
        for k, v in changes.items():
            q.pop(k, None)
            if v:
                q[k] = v
        return q.urlencode()

    @property
    def querystring(self) -> str:
        """The current filters and sort, without the page, for paging links."""
        return self._query(sort=self.request.GET.get("sort", ""))

    @property
    def columns(self) -> list[Column]:
        return [c for c in self.spec.columns if self.show[c.key]]

    @property
    def headers(self) -> list[dict]:
        current, desc = self.sort.removeprefix("-"), self.sort.startswith("-")
        out = []
        for c in self.columns:
            h = {"label": c.label, "num": c.num, "url": None, "arrow": "", "aria": ""}
            if c.sortable:
                active = c.key == current
                h["url"] = "?" + self._query(sort=c.key if active and desc or not active else f"-{c.key}")
                if active:
                    h["arrow"], h["aria"] = ("▼", "descending") if desc else ("▲", "ascending")
            out.append(h)
        return out

    @property
    def picker(self) -> list[dict]:
        return [{"key": c.key, "label": c.label, "checked": self.show[c.key], "always": c.always}
                for c in self.spec.columns]

    @property
    def colspan(self) -> int:
        return len(self.visible)


def _none_last(value, desc):
    # Python can't compare None with values; keep blanks at the end either way.
    missing = value is None or value == ""
    if missing:
        value = 0
    elif isinstance(value, str):
        value = value.lower()
    return (not missing, value) if desc else (missing, value)


# ---- the Period filter on lists ----

def _optional(label):
    from ledger.forms import date_field

    f = date_field(label)
    f.required = False
    return f


class ListPeriodForm(RangePeriodMixin, forms.Form):
    period_choices = LIST_CHOICES
    start = _optional("From")
    end = _optional("To")

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise forms.ValidationError("The start date must be on or before the end date.")
        return data


def period_filter(request, queryset, field_name: str = "date") -> tuple[Any, ListPeriodForm]:
    """Narrow a list to the chosen period. Invalid dates show their error and filter nothing."""
    form = ListPeriodForm({k: request.GET.get(k, "") for k in ("period", "start", "end")})
    if form.is_valid():
        d = form.cleaned_data
        if d.get("start"):
            queryset = queryset.filter(**{f"{field_name}__gte": d["start"]})
        if d.get("end"):
            queryset = queryset.filter(**{f"{field_name}__lte": d["end"]})
    return queryset, form
