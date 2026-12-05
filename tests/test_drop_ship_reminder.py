"""Drop-ship reminder on Month close (Task 1 of the posting review fixes plan)."""
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from contacts.models import Vendor
from ledger.periods import close_period, close_problems
from purchasing.posting.bills import bill_from_po
from purchasing.posting.orders import create_drop_ship_pos
from sales.models import Fulfillment
from sales.posting.invoices import invoice_from_order, void_invoice
from sales.posting.orders import OrderLineSpec, create_order
from sales.reports import drop_ship_reminder, drop_ship_unbilled_by_month

D = Decimal
TODAY = date(2026, 12, 5)


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(timezone, "localdate", lambda *a, **k: TODAY)


@pytest.fixture
def setup(inv_settings, purchasing_settings, sales_settings):
    Vendor.objects.create(name="Acme Mfg")


@pytest.fixture
def gadget(setup, make_item):
    return make_item("GADGET", sale_price="9.5000", purchase_cost="4.0000")


@pytest.fixture
def widget(setup, make_item):
    return make_item("WIDGET", sale_price="5.0000", purchase_cost="2.0000")


def order(customer, user, item, qty, price, fulfillment=Fulfillment.DROP_SHIP, day=date(2026, 10, 1)):
    extra = {"drop_ship_vendor": "Acme Mfg"} if fulfillment == Fulfillment.DROP_SHIP else {}
    return create_order(customer=customer, date=day, user=user, lines=[
        OrderLineSpec(item, qty, D(price), fulfillment=fulfillment, **extra)])


def invoice(o, user, day, qty=None):
    line = o.lines.get()
    return invoice_from_order(o, date=day, quantities={line.pk: qty or line.quantity}, user=user,
                              allow_negative=True)


def test_counts_and_totals_by_invoice_month(customer, admin_user, gadget, widget):
    a = order(customer, admin_user, gadget, 3, "9.50")
    invoice(a, admin_user, date(2026, 10, 5), qty=1)
    invoice(a, admin_user, date(2026, 11, 3), qty=2)
    b = order(customer, admin_user, gadget, 10, "125.00")
    invoice(b, admin_user, date(2026, 11, 20))
    # Stock lines are left out.
    invoice(order(customer, admin_user, widget, 1, "5.00", fulfillment=Fulfillment.STOCK), admin_user,
            date(2026, 10, 9))
    assert drop_ship_unbilled_by_month() == {(2026, 10): (1, D("9.50")), (2026, 11): (2, D("1269.00"))}


def test_billed_lines_and_void_invoices_are_left_out(customer, admin_user, gadget):
    a = order(customer, admin_user, gadget, 3, "9.50")
    invoice(a, admin_user, date(2026, 10, 5))
    (po,) = create_drop_ship_pos(a, user=admin_user, date=date(2026, 10, 2))
    bill_from_po(po, date=date(2026, 10, 8), vendor_invoice_number="V-1",
                 quantities={po.lines.get().pk: 3}, user=admin_user)
    assert drop_ship_unbilled_by_month() == {}
    b = order(customer, admin_user, gadget, 2, "9.50")
    inv2 = invoice(b, admin_user, date(2026, 10, 6))
    assert drop_ship_unbilled_by_month() == {(2026, 10): (1, D("19.00"))}
    void_invoice(inv2, user=admin_user, reason="Mistake", date=date(2026, 10, 7))
    assert drop_ship_unbilled_by_month() == {}


def test_reminder_text():
    counts = {(2026, 11): (3, D("1250.00")), (2026, 10): (1, D("125.00"))}
    assert drop_ship_reminder(2026, 11, counts) == (
        "3 drop-ship lines invoiced in November 2026 have no vendor bill yet (1,250.00 in sales).")
    assert drop_ship_reminder(2026, 10, counts) == (
        "1 drop-ship line invoiced in October 2026 has no vendor bill yet (125.00 in sales).")
    assert drop_ship_reminder(2026, 9, counts) == ""


def page(client, user):
    client.force_login(user)
    return client.get(reverse("books:periods")).content.decode()


def row(body, label):
    start = body.index(f'<td class="nowrap">{label}</td>')
    return body[start:body.index("</tr>", start)]


def test_month_close_shows_the_reminder_with_the_report_link(client, admin_user, customer, gadget):
    a = order(customer, admin_user, gadget, 3, "9.50")
    invoice(a, admin_user, date(2026, 10, 5))
    body = page(client, admin_user)
    oct_row = row(body, "October 2026")
    assert "1 drop-ship line invoiced in October 2026 has no vendor bill yet (28.50 in sales)." in oct_row
    assert reverse("reports:drop-ship-awaiting-bill") in oct_row
    assert "Drop shipments awaiting bill" in oct_row
    assert "drop-ship line" not in row(body, "November 2026")


def test_ready_month_still_reads_ready_and_closing_is_not_blocked(client, admin_user, customer, gadget):
    a = order(customer, admin_user, gadget, 3, "9.50")
    invoice(a, admin_user, date(2026, 10, 5))
    assert close_problems(2026, 10) == []
    oct_row = row(page(client, admin_user), "October 2026")
    assert "Ready to close" in oct_row and "Not ready" not in oct_row
    assert close_period(2026, 10, admin_user).is_closed


def test_not_shown_on_a_closed_month_or_the_month_in_progress(client, admin_user, customer, gadget):
    a = order(customer, admin_user, gadget, 3, "9.50")
    invoice(a, admin_user, date(2026, 10, 5), qty=1)
    invoice(a, admin_user, date(2026, 12, 2), qty=2)
    close_period(2026, 10, admin_user)
    body = page(client, admin_user)
    assert "drop-ship line" not in row(body, "October 2026")
    assert "drop-ship line" not in row(body, "December 2026")
