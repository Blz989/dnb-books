"""Every converted list screen: all columns on line up with their cells, every sortable column sorts, Period works."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import get_resolver, reverse

from core.listing import REGISTRY

# list key -> (path, has a Period filter)
LISTS = {
    "invoices": ("/sales/invoices/", True),
    "sales_orders": ("/sales/orders/", True),
    "customer_payments": ("/sales/payments/", True),
    "credit_notes": ("/sales/credits/", True),
    "deposits": ("/sales/deposits/", True),
    "bills": ("/purchasing/bills/", True),
    "purchase_orders": ("/purchasing/orders/", True),
    "vendor_payments": ("/purchasing/payments/", True),
    "vendor_credits": ("/purchasing/credits/", True),
    "vendors": ("/vendors/", False),
    "customers": ("/customers/", False),
    "items": ("/items/", False),
    "journal_entries": ("/books/journal/", True),
    "adjustments": ("/items/adjustments/", True),
    "transfers": ("/banking/transfers/", True),
}


def _cells(html):
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    head = html.split("<thead>")[1].split("</thead>")[0]
    rows = [r for r in body.split("</tr>") if "<td" in r and 'class="empty"' not in r]
    return head.count("<th"), [r.count("<td") for r in rows]


@pytest.fixture
def seeded(db):
    get_resolver().url_patterns  # noqa: B018  (imports every view, which registers every list)
    call_command("seed_demo", verbosity=0)
    user = get_user_model().objects.get(username="demo")
    _a_transfer(user)  # the demo data has none
    return user


def _a_transfer(user):
    from datetime import date
    from decimal import Decimal

    from banking.models import AccountKind, BankAccount, TransferKind
    from banking.transfers import create_transfer
    from ledger.models import Account

    def bank(number, kind):
        acct = Account.objects.get(number=number)
        return BankAccount.objects.filter(ledger_account=acct).first() or BankAccount.objects.create(
            ledger_account=acct, kind=kind, mask=number)

    create_transfer(date=date(2026, 11, 20), from_account=bank("1000", AccountKind.CHECKING),
                    to_account=bank("2100", AccountKind.CARD), amount=Decimal("150.00"), kind=TransferKind.CARD_PAYOFF,
                    user=user)


def test_every_list(client, seeded):
    client.force_login(seeded)
    for key, (path, has_period) in LISTS.items():
        spec = REGISTRY[key]
        everything = [c.key for c in spec.columns]
        client.post(reverse("lists:columns", args=[key]), {"columns": everything, "next": path})
        resp = client.get(path)
        assert resp.status_code == 200, key
        heads, rows = _cells(resp.content.decode())
        assert rows, f"{key}: the demo data has no rows"
        assert set(rows) == {heads}, f"{key}: {heads} headings but rows have {set(rows)} cells"
        for col in spec.columns:
            if col.sortable:
                for sort in (col.key, f"-{col.key}"):
                    resp = client.get(path, {"sort": sort})
                    assert resp.status_code == 200 and resp.context["table"].sort == sort, (key, sort)
        if has_period:
            resp = client.get(path, {"period": "last_year"})
            assert resp.status_code == 200 and resp.context["period_form"]["period"].value() == "last_year", key
            assert 'name="period"' in resp.content.decode()
        html = client.get(path).content.decode()
        assert re.search(r'<summary class="btn">Columns</summary>', html), key


def test_sort_by_balance_matches_the_shown_balances(client, seeded):
    client.force_login(seeded)
    rows = client.get("/sales/invoices/", {"sort": "-balance"}).context["rows"]
    balances = [r["balance"] for r in rows]
    assert balances == sorted(balances, reverse=True)
