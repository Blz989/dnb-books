"""Parallel month check: pairing Zoho's documents with DNB Books' for one month (Task 2)."""
from datetime import date
from decimal import Decimal as D

import pytest
from django.utils import timezone

from contacts.models import Customer
from items.models import ItemType
from migration import parallel
from migration.parallel import Doc, document_check, dnb_docs, pair, zoho_docs
from migration.zoho.reader import ZohoExport
from purchasing.models import VendorPaymentMethod
from purchasing.posting.bills import BillExpenseSpec, create_bill, void_bill
from purchasing.posting.credits import AllowanceLineSpec, create_allowance_credit
from purchasing.posting.payments import pay_vendor
from sales.models import PaymentMethod
from sales.posting.invoices import InvoiceLineSpec, create_invoice, void_invoice
from sales.posting.receipts import CreditLineSpec, create_credit_note, receive_payment

NOV = (date(2026, 11, 1), date(2026, 11, 30))


def doc(party, number, day, amount, ref=""):
    return Doc(party=party, number=number, date=date(2026, 11, day), amount=D(amount), ref=ref)


def results(pairs):
    return [(p.zoho.number if p.zoho else None, p.dnb.number if p.dnb else None, p.result) for p in pairs]


# ---- pairing rules (no database) ----
def test_same_party_date_and_amount_match_whatever_the_numbers():
    pairs = pair("invoices", [doc("Acme", "INV-9001", 3, "100.00")], [doc("Acme", "INV-000045", 3, "100.00")])
    assert results(pairs) == [("INV-9001", "INV-000045", "Match")]


def test_party_names_ignore_case_and_outer_spaces():
    pairs = pair("invoices", [doc(" ACME  ", "Z1", 3, "100.00")], [doc("Acme", "D1", 3, "100.00")])
    assert results(pairs) == [("Z1", "D1", "Match")]


def test_date_up_to_seven_days_apart_is_date_differs():
    pairs = pair("invoices", [doc("Acme", "Z1", 3, "100.00")], [doc("Acme", "D1", 10, "100.00")])
    assert results(pairs) == [("Z1", "D1", "Date differs")]


def test_eight_days_apart_is_two_leftovers():
    pairs = pair("invoices", [doc("Acme", "Z1", 3, "100.00")], [doc("Acme", "D1", 11, "100.00")])
    assert sorted(results(pairs), key=str) == sorted(
        [("Z1", None, "Only in Zoho"), (None, "D1", "Only in DNB Books")], key=str)


def test_same_date_different_amount_is_amount_differs():
    pairs = pair("invoices", [doc("Acme", "Z1", 3, "100.00")], [doc("Acme", "D1", 3, "110.00")])
    assert results(pairs) == [("Z1", "D1", "Amount differs")]


def test_different_party_never_pairs():
    pairs = pair("invoices", [doc("Acme", "Z1", 3, "100.00")], [doc("Birch", "D1", 3, "100.00")])
    assert {r for _, _, r in results(pairs)} == {"Only in Zoho", "Only in DNB Books"}


def test_each_document_is_used_once():
    zoho = [doc("Acme", "Z1", 3, "100.00"), doc("Acme", "Z2", 3, "100.00")]
    dnb = [doc("Acme", "D1", 3, "100.00")]
    assert sorted(results(pair("invoices", zoho, dnb)), key=str) == sorted(
        [("Z1", "D1", "Match"), ("Z2", None, "Only in Zoho")], key=str)


def test_exact_matches_win_before_near_ones():
    # D1 is 2 days from Z1 and an exact match for Z2; the exact pass runs first, so Z1 is left for D2.
    zoho = [doc("Acme", "Z1", 1, "100.00"), doc("Acme", "Z2", 3, "100.00")]
    dnb = [doc("Acme", "D1", 3, "100.00"), doc("Acme", "D2", 5, "100.00")]
    assert sorted(results(pair("invoices", zoho, dnb))) == [("Z1", "D2", "Date differs"), ("Z2", "D1", "Match")]


def test_bills_pair_by_vendor_invoice_number_first():
    zoho = [doc("Pioneer", "V-778", 3, "250.00", ref="V-778")]
    dnb = [doc("Pioneer", "BILL-00012", 9, "255.00", ref=" v-778 "), doc("Pioneer", "BILL-00013", 3, "250.00")]
    pairs = pair("bills", zoho, dnb)
    assert sorted(results(pairs), key=str) == sorted(
        [("V-778", "BILL-00012", "Amount differs"), (None, "BILL-00013", "Only in DNB Books")], key=str)


def test_bill_by_number_with_only_a_date_difference():
    pairs = pair("bills", [doc("Pioneer", "V-1", 3, "250.00", ref="V-1")], [doc("Pioneer", "BILL-1", 20, "250.00", ref="V-1")])
    assert results(pairs) == [("V-1", "BILL-1", "Date differs")]


def test_vendor_invoice_number_only_counts_on_bills():
    pairs = pair("invoices", [doc("Acme", "X-1", 3, "100.00")], [doc("Acme", "D1", 20, "50.00", ref="X-1")])
    assert {r for _, _, r in results(pairs)} == {"Only in Zoho", "Only in DNB Books"}


# ---- reading Zoho's side ----
def export(**files):
    return ZohoExport(files=files)


def test_zoho_invoices_one_per_id_in_the_month_not_void():
    rows = [
        {"Invoice ID": "1", "Invoice Number": "INV-1", "Invoice Date": "2026-11-03", "Invoice Status": "Paid",
         "Customer Name": "Acme", "Total": "1,000.00"},
        {"Invoice ID": "1", "Invoice Number": "INV-1", "Invoice Date": "2026-11-03", "Invoice Status": "Paid",
         "Customer Name": "Acme", "Total": "1,000.00"},  # second line of the same invoice
        {"Invoice ID": "2", "Invoice Number": "INV-2", "Invoice Date": "2026-11-04", "Invoice Status": "Void",
         "Customer Name": "Acme", "Total": "50.00"},
        {"Invoice ID": "3", "Invoice Number": "INV-3", "Invoice Date": "2026-10-31", "Invoice Status": "Paid",
         "Customer Name": "Acme", "Total": "70.00"},
        {"Invoice ID": "4", "Invoice Number": "INV-4", "Invoice Date": "2026-12-01", "Invoice Status": "Open",
         "Customer Name": "Acme", "Total": "70.00"},
    ]
    docs = zoho_docs(export(invoices=rows), "invoices", *NOV)
    assert docs == [Doc("Acme", "INV-1", date(2026, 11, 3), D("1000.00"))]


def test_zoho_bills_skip_void_and_carry_the_bill_number_as_reference():
    rows = [
        {"Bill ID": "7", "Bill Number": "V-1", "Bill Date": "2026-11-05", "Bill Status": "Open",
         "Vendor Name": "Pioneer", "Total": "250.00"},
        {"Bill ID": "8", "Bill Number": "V-2", "Bill Date": "2026-11-05", "Bill Status": "void",
         "Vendor Name": "Pioneer", "Total": "9.00"},
    ]
    assert zoho_docs(export(bills=rows), "bills", *NOV) == [
        Doc("Pioneer", "V-1", date(2026, 11, 5), D("250.00"), ref="V-1")]


def test_zoho_payments_read_amount_once_per_payment():
    rows = [
        {"CustomerPayment ID": "p1", "Payment Number": "17", "Date": "2026-11-10", "Customer Name": "Acme",
         "Amount": "300.00", "Invoice Number": "INV-1", "Amount Applied to Invoice": "200.00"},
        {"CustomerPayment ID": "p1", "Payment Number": "17", "Date": "2026-11-10", "Customer Name": "Acme",
         "Amount": "300.00", "Invoice Number": "INV-2", "Amount Applied to Invoice": "100.00"},
    ]
    assert zoho_docs(export(customer_payments=rows), "customer_payments", *NOV) == [
        Doc("Acme", "17", date(2026, 11, 10), D("300.00"))]


def test_zoho_vendor_payments_credit_notes_and_vendor_credits():
    ex = export(
        vendor_payments=[{"VendorPayment ID": "v1", "Payment Number": "8", "Date": "2026-11-11",
                          "Vendor Name": "Pioneer", "Amount": "250.00"}],
        credit_notes=[{"CreditNotes ID": "c1", "Credit Note Number": "CN-1", "Credit Note Date": "2026-11-12",
                       "Customer Name": "Acme", "Total": "30.00"}],
        vendor_credits=[{"Vendor Credit ID": "vc1", "Vendor Credit Number": "VC-1", "Vendor Credit Date": "2026-11-13",
                         "Vendor Name": "Pioneer", "Total": "15.00"}],
    )
    assert zoho_docs(ex, "vendor_payments", *NOV) == [Doc("Pioneer", "8", date(2026, 11, 11), D("250.00"))]
    assert zoho_docs(ex, "credit_notes", *NOV) == [Doc("Acme", "CN-1", date(2026, 11, 12), D("30.00"))]
    assert zoho_docs(ex, "vendor_credits", *NOV) == [Doc("Pioneer", "VC-1", date(2026, 11, 13), D("15.00"))]


def test_a_missing_zoho_file_reads_as_no_documents():
    assert zoho_docs(export(), "credit_notes", *NOV) == []


# ---- reading DNB's side ----
@pytest.fixture
def books(inv_settings, sales_settings, purchasing_settings, make_item):
    return make_item("SVC", item_type=ItemType.NON_STOCK, costing_method="", cogs_account=None,
                     inventory_account=None)


def _invoice(customer, user, day, item, price):
    return create_invoice(customer=customer, date=day, user=user, lines=[InvoiceLineSpec(item, 1, D(price))])


def test_dnb_invoices_in_the_month_leave_out_void_and_deleted(books, customer, admin_user):
    keep = _invoice(customer, admin_user, date(2026, 11, 3), books, "100.00")
    voided = _invoice(customer, admin_user, date(2026, 11, 4), books, "40.00")
    void_invoice(voided, user=admin_user, reason="Wrong", date=date(2026, 11, 4))
    deleted = _invoice(customer, admin_user, date(2026, 11, 5), books, "60.00")
    void_invoice(deleted, user=admin_user, reason="Wrong", date=date(2026, 11, 5))
    deleted.deleted_at = timezone.now()
    deleted.save(update_fields=["deleted_at"])
    _invoice(customer, admin_user, date(2026, 12, 1), books, "70.00")
    docs = dnb_docs("invoices", *NOV)
    assert [(d.party, d.number, d.date, d.amount) for d in docs] == [
        ("Acme Builders", keep.number, date(2026, 11, 3), D("100.00"))]
    assert docs[0].url == f"/sales/invoices/{keep.number}/"


def test_dnb_bills_carry_the_vendor_invoice_number(books, vendor, admin_user, expense):
    bill = create_bill(vendor=vendor, date=date(2026, 11, 6), vendor_invoice_number="V-778", user=admin_user,
                       expense_lines=[BillExpenseSpec(expense, D("250.00"))])
    voided = create_bill(vendor=vendor, date=date(2026, 11, 7), vendor_invoice_number="V-779", user=admin_user,
                         expense_lines=[BillExpenseSpec(expense, D("10.00"))])
    void_bill(voided, user=admin_user, reason="Duplicate")
    docs = dnb_docs("bills", *NOV)
    assert [(d.party, d.number, d.amount, d.ref) for d in docs] == [("Acme Supply", bill.number, D("250.00"), "V-778")]
    assert docs[0].url == f"/purchasing/bills/{bill.number}/"


def test_dnb_payments_and_credits(books, customer, vendor, admin_user, expense, cash):
    pmt = receive_payment(customer=customer, date=date(2026, 11, 10), method=PaymentMethod.ACH, amount=D("300.00"),
                          user=admin_user, bank_account=cash)
    cn = create_credit_note(customer=customer, date=date(2026, 11, 12), user=admin_user, reason="Damaged",
                            lines=[CreditLineSpec("Damaged", D("30.00"))])
    vp = pay_vendor(vendor=vendor, date=date(2026, 11, 11), method=VendorPaymentMethod.ACH, amount=D("250.00"),
                    paid_from=cash, user=admin_user)
    vc = create_allowance_credit(vendor=vendor, date=date(2026, 11, 13), user=admin_user, reason="Short",
                                 lines=[AllowanceLineSpec(expense, D("15.00"), "Short")])
    assert [(d.number, d.amount) for d in dnb_docs("customer_payments", *NOV)] == [(pmt.number, D("300.00"))]
    assert [(d.number, d.amount) for d in dnb_docs("credit_notes", *NOV)] == [(cn.number, D("30.00"))]
    assert [(d.number, d.amount) for d in dnb_docs("vendor_payments", *NOV)] == [(vp.number, D("250.00"))]
    assert [(d.number, d.amount) for d in dnb_docs("vendor_credits", *NOV)] == [(vc.number, D("15.00"))]


# ---- the whole check ----
def test_document_check_counts_totals_and_exceptions(books, customer, admin_user):
    _invoice(customer, admin_user, date(2026, 11, 3), books, "100.00")
    _invoice(customer, admin_user, date(2026, 11, 9), books, "80.00")
    Customer.objects.create(name="Birch Lane")
    rows = [
        {"Invoice ID": "1", "Invoice Number": "INV-9001", "Invoice Date": "2026-11-03", "Invoice Status": "Paid",
         "Customer Name": "Acme Builders", "Total": "100.00"},
        {"Invoice ID": "2", "Invoice Number": "INV-9002", "Invoice Date": "2026-11-20", "Invoice Status": "Open",
         "Customer Name": "Birch Lane", "Total": "45.00"},
    ]
    check = {r.kind: r for r in document_check(export(invoices=rows), *NOV)}
    assert list(check) == list(parallel.KINDS)
    inv = check["invoices"]
    assert inv.label == "Invoices"
    assert (inv.zoho_count, inv.zoho_total, inv.dnb_count, inv.dnb_total) == (2, D("145.00"), 2, D("180.00"))
    assert inv.difference == D("-35.00")
    assert inv.matched == 1
    assert sorted(p.result for p in inv.exceptions) == ["Only in DNB Books", "Only in Zoho"]
    assert check["bills"].pairs == [] and check["bills"].matched == 0
