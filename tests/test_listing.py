"""The shared list machinery (core.listing): sorting across pages, saved columns and sort, the Period filter."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from contacts.models import Customer
from core.listing import REGISTRY, Column, ListSpec, Table
from core.models import ListPreference
from items.models import ItemType
from sales import lists
from sales.posting.invoices import InvoiceLineSpec, create_invoice

D = Decimal
URL = "/sales/invoices/"


@pytest.fixture
def service(sales_settings, make_item):
    return make_item("SVC", item_type=ItemType.NON_STOCK, costing_method="", cogs_account=None, inventory_account=None)


@pytest.fixture
def many(service, customer, admin_user):
    """55 invoices, more than one page. Amounts rise as dates get older, so amount order is the reverse of date order."""
    today = timezone.localdate()
    zed = Customer.objects.create(name="zed hardware")
    out = []
    for n in range(55):
        who = zed if n == 54 else customer
        out.append(create_invoice(customer=who, date=today - timedelta(days=n), user=admin_user,
                                  lines=[InvoiceLineSpec(service, 1, D(10 + n))]))
    return out


def numbers(resp):
    return [r["invoice"].number for r in resp.context["rows"]]


def test_default_sort_is_newest_first(client, admin_user, many):
    client.force_login(admin_user)
    resp = client.get(URL)
    assert numbers(resp)[0] == many[0].number and len(numbers(resp)) == 50


def test_sort_covers_every_page(client, admin_user, many):
    client.force_login(admin_user)
    resp = client.get(URL, {"sort": "-total"})
    assert numbers(resp)[0] == many[54].number  # the largest is the oldest, on page 2 by date
    resp = client.get(URL, {"sort": "-total", "page": 2})
    assert numbers(resp) == [i.number for i in many[:5]][::-1]


def test_text_sort_ignores_case(client, admin_user, many):
    client.force_login(admin_user)
    resp = client.get(URL, {"sort": "-customer"})
    assert numbers(resp)[0] == many[54].number  # "zed hardware" after "Acme ..." despite the lower case


def test_heading_links_and_arrow(client, admin_user, many):
    client.force_login(admin_user)
    html = client.get(URL, {"sort": "total", "q": "INV & co"}).content.decode()
    assert 'aria-sort="ascending"' in html and "▲" in html
    assert 'href="?q=INV+%26+co&amp;sort=-total"' in html  # clicking again reverses; the search stays, encoded
    assert 'href="?q=INV+%26+co&amp;sort=customer"' in html
    assert '<th class="num">Units' not in html


def test_unsortable_and_unknown_sort_fall_back(client, admin_user, many):
    client.force_login(admin_user)
    for bad in ("status", "-days_overdue", "id", "customer__name", "; drop"):
        assert client.get(URL, {"sort": bad}).context["table"].sort == "-date"


def test_last_sort_is_remembered(client, admin_user, standard_user, many):
    client.force_login(admin_user)
    client.get(URL, {"sort": "-balance"})
    assert client.get(URL).context["table"].sort == "-balance"
    client.force_login(standard_user)
    assert client.get(URL).context["table"].sort == "-date"


def test_paging_links_keep_sort_and_filters(client, admin_user, many):
    client.force_login(admin_user)
    html = client.get(URL, {"sort": "total", "status": "OPEN"}).content.decode()
    assert 'href="?status=OPEN&amp;sort=total&amp;page=2"' in html


# ---- columns ----

def save(client, *columns, **extra):
    return client.post(reverse("lists:columns", args=["invoices"]), {"columns": list(columns), "next": URL, **extra})


def test_default_columns_are_todays(client, admin_user, many):
    client.force_login(admin_user)
    table = client.get(URL).context["table"]
    assert [c.label for c in table.columns] == ["Invoice", "Customer", "Date", "Due", "Total", "Balance", "Status"]


def test_add_and_hide_columns(client, admin_user, many):
    client.force_login(admin_user)
    resp = save(client, "customer", "total", "created_by")
    assert resp.status_code == 302 and resp["Location"] == URL
    resp = client.get(URL)
    html = resp.content.decode()
    assert [c.key for c in resp.context["table"].columns] == ["number", "customer", "total", "created_by"]
    assert "Columns saved." in html and ">Due<" not in html and admin_user.get_username() in html
    # Every row has one cell per heading.
    row = html.split("<tbody>")[1].split("</tr>")[0]
    assert row.count("<td") == 4


def test_first_column_always_shown_and_unknown_keys_ignored(client, admin_user, many):
    client.force_login(admin_user)
    save(client, "nonsense", "date")
    assert ListPreference.objects.get().columns == ["number", "date"]


def test_hidden_column_cannot_be_the_sort(client, admin_user, many):
    client.force_login(admin_user)
    client.get(URL, {"sort": "total"})
    save(client, "date")
    assert client.get(URL).context["table"].sort == "-date"
    assert client.get(URL, {"sort": "total"}).context["table"].sort == "-date"


def test_saving_the_same_columns_says_nothing(client, admin_user, many):
    client.force_login(admin_user)
    assert save(client, "customer", "date", "due", "total", "balance", "status").status_code == 302
    assert "Columns saved." not in client.get(URL).content.decode()
    assert not ListPreference.objects.exists()


def test_reset(client, admin_user, many):
    client.force_login(admin_user)
    save(client, "date")
    client.get(URL, {"sort": "date"})
    save(client, reset="1")
    resp = client.get(URL)
    assert "Columns reset to default." in resp.content.decode()
    assert resp.context["table"].sort == "-date" and len(resp.context["table"].columns) == 7


def test_columns_are_per_user(client, admin_user, standard_user, many):
    client.force_login(admin_user)
    save(client, "date")
    client.force_login(standard_user)
    assert len(client.get(URL).context["table"].columns) == 7


def test_save_needs_sign_in_post_and_a_known_list(client, admin_user):
    url = reverse("lists:columns", args=["invoices"])
    assert client.post(url, {"columns": ["date"]}).status_code == 302 and not ListPreference.objects.exists()
    client.force_login(admin_user)
    assert client.get(url).status_code == 405
    assert client.post(reverse("lists:columns", args=["nope"]), {}).status_code == 404


def test_next_must_be_local(client, admin_user):
    client.force_login(admin_user)
    resp = client.post(reverse("lists:columns", args=["invoices"]), {"columns": ["date"], "next": "https://evil.example/"})
    assert resp["Location"] == "/"


def test_every_list_has_one_always_column_first():
    from django.urls import get_resolver

    get_resolver().url_patterns  # noqa: B018  (imports every view, which registers every list)
    assert "invoices" in REGISTRY
    for spec in REGISTRY.values():
        assert spec.columns[0].always and sum(c.always for c in spec.columns) == 1, spec.key
        assert spec.by_key[spec.default_sort.removeprefix("-")].sortable, spec.key


# ---- the Period filter ----

def test_period_filters_a_list(client, admin_user, many):
    client.force_login(admin_user)
    today = timezone.localdate()
    resp = client.get(URL, {"period": "today"})
    assert numbers(resp) == [many[0].number]
    assert resp.context["period_form"]["start"].value() == today.isoformat()
    resp = client.get(URL, {"period": "custom", "start": (today - timedelta(days=2)).isoformat(), "end": today.isoformat()})
    assert len(numbers(resp)) == 3


def test_all_dates_is_the_default(client, admin_user, many):
    client.force_login(admin_user)
    resp = client.get(URL)
    assert resp.context["period_form"]["period"].value() == "all" and resp.context["page"].paginator.count == 55


def test_bad_period_dates_show_an_error_and_filter_nothing(client, admin_user, many):
    client.force_login(admin_user)
    resp = client.get(URL, {"period": "custom", "start": "2026-12-31", "end": "2026-01-01"})
    assert "The start date must be on or before the end date." in resp.content.decode()
    assert resp.context["page"].paginator.count == 55


# ---- Table on its own ----

def test_row_sort_in_python(rf, admin_user, customer):
    from core.listing import ROW

    spec = ListSpec("test_customers", [Column("name", "Name", "name", always=True),
                                       Column("balance", "Balance", ROW, num=True)], default_sort="name")
    other = Customer.objects.create(name="Beta")
    none = Customer.objects.create(name="Gamma")
    req = rf.get("/", {"sort": "-balance"})
    req.user = admin_user
    balances = {customer.pk: D("5"), other.pk: D("9")}
    table = Table(req, spec, Customer.objects.all(), row_keys={"balance": lambda c: balances.get(c.pk)})
    assert [c.name for c in table.page] == ["Beta", customer.name, "Gamma"]
    req = rf.get("/", {"sort": "balance"})
    req.user = admin_user
    table = Table(req, spec, Customer.objects.all(), row_keys={"balance": lambda c: balances.get(c.pk)})
    assert [c.name for c in table.page] == [customer.name, "Beta", "Gamma"]  # blanks last either way
    del REGISTRY["test_customers"]
    assert none.pk


def test_lists_module_registers(db):
    assert lists.INVOICES is REGISTRY["invoices"]


def test_void_invoice_sorts_by_the_balance_shown(client, admin_user, many):
    from sales.posting.invoices import void_invoice

    void_invoice(many[54], user=admin_user, reason="mistake")  # the largest total
    client.force_login(admin_user)
    rows = client.get(URL, {"sort": "-balance"}).context["rows"]
    assert rows[0]["invoice"] == many[53]
    rows = client.get(URL, {"sort": "balance"}).context["rows"]
    assert rows[0]["invoice"] == many[54] and rows[0]["balance"] == 0
