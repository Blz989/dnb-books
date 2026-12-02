"""Columns and sort keys for the purchasing and vendor list screens (spec 2.1)."""
from django.db.models import F

from core.listing import ROW, Column, ListSpec, text, unless_void
from sales.balances import active_q, sum_of

from .models import (
    BillExpenseLine, BillItemLine, BillPaymentApplication, PurchaseOrderLine, VendorCreditApplication, VendorCreditLine,
)


def _bill_total():
    return sum_of(BillItemLine.objects.all(), "bill") + sum_of(BillExpenseLine.objects.all(), "bill")


def _bill_paid():
    return (sum_of(BillPaymentApplication.objects.filter(active_q(None)), "bill")
            + sum_of(VendorCreditApplication.objects.filter(active_q(None)), "bill"))


BILLS = ListSpec("bills", [
    Column("number", "Bill", "number", always=True),
    Column("vendor", "Vendor", text("vendor__name")),
    Column("vendor_invoice", "Vendor invoice", text("vendor_invoice_number")),
    Column("date", "Date", "date"),
    Column("due", "Due", "due_date"),
    Column("total", "Total", _bill_total(), num=True),
    Column("balance", "Balance", unless_void(_bill_total() - _bill_paid()), num=True),
    Column("status", "Status"),
    Column("purchase_order", "Purchase order", "purchase_order__number", default=False),
    Column("terms", "Terms", "terms", default=False),
    Column("paid", "Amount paid", unless_void(_bill_paid(), None), num=True, default=False),
    Column("days_overdue", "Days overdue", num=True, default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


PURCHASE_ORDERS = ListSpec("purchase_orders", [
    Column("number", "Order", "number", always=True),
    Column("vendor", "Vendor", text("vendor__name")),
    Column("date", "Date", "date"),
    Column("expected", "Expected", "expected_date"),
    Column("status", "Status", "status"),
    Column("total", "Total", sum_of(PurchaseOrderLine.objects.annotate(amount=F("quantity") * F("price")), "order", "amount"),
           num=True),
    Column("left", "Units left to bill", num=True),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


VENDOR_PAYMENTS = ListSpec("vendor_payments", [
    Column("number", "Payment", "number", always=True),
    Column("vendor", "Vendor", text("vendor__name")),
    Column("date", "Date", "date"),
    Column("method", "Method", "method"),
    Column("paid_from", "Paid from", text("paid_from__name")),
    Column("amount", "Amount", "amount", num=True),
    Column("unapplied", "Unapplied", unless_void(
        F("amount") - sum_of(BillPaymentApplication.objects.filter(active_q(None)), "payment")), num=True),
    Column("status", "Status", "status"),
    Column("check_number", "Check number", "check_number", default=False),
    Column("reference", "Reference", text("reference"), default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


def _credit_total():
    return sum_of(VendorCreditLine.objects.all(), "credit")


VENDOR_CREDITS = ListSpec("vendor_credits", [
    Column("number", "Credit", "number", always=True),
    Column("vendor", "Vendor", text("vendor__name")),
    Column("date", "Date", "date"),
    Column("kind", "Kind", "kind"),
    Column("total", "Total", _credit_total(), num=True),
    Column("unapplied", "Unapplied", unless_void(
        _credit_total() - sum_of(VendorCreditApplication.objects.filter(active_q(None)), "credit")), num=True),
    Column("status", "Status", "status"),
    Column("reason", "Reason", text("reason"), default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


VENDORS = ListSpec("vendors", [
    Column("name", "Vendor", text("name"), always=True),
    Column("contact", "Contact", text("contact_name")),
    Column("terms", "Terms", "terms"),
    Column("is_1099", "1099", "is_1099"),
    Column("balance", "Balance", ROW, num=True),
    Column("status", "Status"),
    Column("email", "Email", text("email"), default=False),
    Column("phone", "Phone", "phone", default=False),
    Column("expense_account", "Default expense account", "default_expense_account__number", default=False),
], default_sort="name")
