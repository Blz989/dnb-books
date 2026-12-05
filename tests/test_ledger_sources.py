"""Stock entries name and link their documents (Task 2 of the posting review fixes plan)."""
import csv
import io
from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from items.models import CostRevision, MovementKind, StockMovement
from items.stock import StockLine, record_movements
from ledger import sources
from ledger.models import JournalEntry
from ledger.reports import general_ledger
from purchasing.posting.bills import BillItemSpec, create_bill
from purchasing.posting.credits import ReturnLineSpec, create_return_credit
from sales.posting.invoices import InvoiceLineSpec, create_invoice, void_invoice

D = Decimal


def d(month, day):
    return date(2026, month, day)


@pytest.fixture
def setup(inv_settings, purchasing_settings, sales_settings):
    return None


@pytest.fixture
def widget(setup, make_item):
    return make_item("WIDGET", sale_price="9.0000", purchase_cost="4.0000")


@pytest.fixture
def bill(vendor, admin_user, widget):
    return create_bill(vendor=vendor, date=d(10, 1), vendor_invoice_number="V-1", user=admin_user,
                       item_lines=[BillItemSpec(widget, 10, D("4.00"))])


def sell(customer, admin_user, widget, qty=2, day=5):
    return create_invoice(customer=customer, date=d(10, day), user=admin_user,
                          lines=[InvoiceLineSpec(widget, qty, D("9.00"))])


def stock_entry(source_type, movement):
    return JournalEntry.objects.get(source_type=source_type, source_id=str(movement.pk))


def test_invoice_cogs_entry_names_and_links_the_invoice(bill, customer, admin_user, widget):
    inv = sell(customer, admin_user, widget)
    movement = StockMovement.objects.get(source_type="sales.invoice", source_id=inv.number)
    src = sources.describe(stock_entry("items.movement", movement))
    assert src == {"label": "Invoice", "number": inv.number, "url": reverse("sales:invoice-detail", args=[inv.number])}


def test_bill_receipt_names_the_bill(bill):
    movement = StockMovement.objects.get(source_type="purchasing.bill", source_id=bill.number)
    src = sources.describe(stock_entry("items.movement", movement))
    assert src == {"label": "Bill", "number": bill.number,
                   "url": reverse("purchasing:bill-detail", args=[bill.number])}


def test_vendor_return_names_the_vendor_credit(bill, vendor, admin_user, widget):
    credit = create_return_credit(vendor=vendor, date=d(10, 10), user=admin_user, reason="Wrong size",
                                  lines=[ReturnLineSpec(widget, 2, D("8.00"))])
    movement = StockMovement.objects.get(source_type="purchasing.vendor_credit", source_id=credit.number)
    src = sources.describe(stock_entry("items.movement", movement))
    assert (src["label"], src["number"]) == ("Vendor credit", credit.number)
    assert src["url"] == reverse("purchasing:credit-detail", args=[credit.number])


def test_a_movement_void_names_the_document(bill, customer, admin_user, widget):
    inv = sell(customer, admin_user, widget)
    movement = StockMovement.objects.get(source_type="sales.invoice", source_id=inv.number)
    void_invoice(inv, user=admin_user, reason="Mistake", date=d(10, 6))
    src = sources.describe(stock_entry("items.void", movement))
    assert (src["label"], src["number"]) == ("Invoice", inv.number)


def test_a_cost_correction_names_the_document(customer, admin_user, vendor, widget):
    inv = create_invoice(customer=customer, date=d(10, 5), user=admin_user, allow_negative=True,
                         lines=[InvoiceLineSpec(widget, 2, D("9.00"))])
    # A receipt dated before the sale changes what the sale cost.
    create_bill(vendor=vendor, date=d(10, 1), vendor_invoice_number="V-9", user=admin_user,
                item_lines=[BillItemSpec(widget, 10, D("6.00"))])
    revision = CostRevision.objects.get(movement__source_id=inv.number)
    src = sources.describe(JournalEntry.objects.get(source_type="items.cost_revision", source_id=str(revision.pk)))
    assert (src["label"], src["number"]) == ("Invoice", inv.number)
    assert src["url"] == reverse("sales:invoice-detail", args=[inv.number])


def test_a_manual_adjustment_keeps_its_name(widget, admin_user):
    (movement,) = record_movements(kind=MovementKind.ADJUSTMENT, date=d(10, 3), user=admin_user,
                                   lines=[StockLine(widget, 5, unit_cost=D("4.00"))])
    src = sources.describe(stock_entry("items.movement", movement))
    assert src == {"label": "Stock movement", "number": str(movement.pk), "url": None}


def test_describe_many_matches_describe(bill, customer, admin_user, widget):
    sell(customer, admin_user, widget)
    entries = list(JournalEntry.objects.order_by("pk"))
    many = sources.describe_many(entries)
    assert set(many) == {e.pk for e in entries}
    for e in entries:
        assert many[e.pk] == sources.describe(e)


def test_general_ledger_shows_the_source_column(client, admin_user, bill, customer, widget, inventory_account):
    inv = sell(customer, admin_user, widget)
    client.force_login(admin_user)
    body = client.get(f"/reports/general-ledger/?account={inventory_account.pk}&start=2026-10-01&end=2026-10-31"
                      ).content.decode()
    assert "<th>Source</th>" in body
    assert f'<a href="{reverse("sales:invoice-detail", args=[inv.number])}">Invoice <span class="nowrap">{inv.number}</span></a>' in body
    assert f'<a href="{reverse("purchasing:bill-detail", args=[bill.number])}">Bill <span class="nowrap">{bill.number}</span></a>' in body


def test_general_ledger_queries_do_not_grow_with_lines(admin_user, bill, customer, widget, inventory_account):
    sell(customer, admin_user, widget, qty=1, day=5)
    with CaptureQueriesContext(connection) as few:
        general_ledger(inventory_account, d(10, 1), d(10, 31))
    for day in (6, 7, 8, 9):
        sell(customer, admin_user, widget, qty=1, day=day)
    with CaptureQueriesContext(connection) as many:
        report = general_ledger(inventory_account, d(10, 1), d(10, 31))
    assert len(report.lines) == 6
    assert len(many) == len(few)
    assert all(l.source for l in report.lines)


def test_general_ledger_csv_adds_a_source_column(client, admin_user, bill, customer, widget, inventory_account):
    inv = sell(customer, admin_user, widget)
    client.force_login(admin_user)
    r = client.get(f"/reports/general-ledger/?account={inventory_account.pk}&start=2026-10-01&end=2026-10-31"
                   "&format=csv")
    rows = list(csv.reader(io.StringIO(r.content.decode())))
    assert rows[0] == ["Date", "Entry", "Reference", "Source", "Description", "Debit", "Credit", "Balance"]
    assert rows[1][3] == "" and rows[1][4] == "Opening balance"
    assert {row[3] for row in rows[2:-1]} == {f"Bill {bill.number}", f"Invoice {inv.number}"}
    assert rows[-1][4] == "Closing balance" and len({len(r) for r in rows}) == 1


# ---- Task 3: vendor return wording ----
def test_vendor_return_memo_reads_return_to_vendor(bill, vendor, admin_user, widget):
    credit = create_return_credit(vendor=vendor, date=d(10, 10), user=admin_user, reason="Wrong size",
                                  lines=[ReturnLineSpec(widget, 2, D("8.00"))])
    movement = StockMovement.objects.get(source_type="purchasing.vendor_credit", source_id=credit.number)
    assert stock_entry("items.movement", movement).memo == "Return to vendor WIDGET"
    from purchasing.posting.credits import void_vendor_credit
    void_vendor_credit(credit, user=admin_user, reason="Kept them", date=d(10, 11))
    assert stock_entry("items.void", movement).memo == "Void of Return to vendor WIDGET: Kept them"


def test_bill_receipt_memo_still_reads_receipt(bill):
    movement = StockMovement.objects.get(source_type="purchasing.bill", source_id=bill.number)
    assert stock_entry("items.movement", movement).memo == "Receipt WIDGET"
