"""Columns and sort keys for the sales list screens (spec 2.1)."""
from django.db.models import Count, F, Sum

from core.listing import Column, ListSpec, text, unless_void

from .balances import active_q, sum_of
from .models import CreditApplication, CreditNoteLine, InvoiceLine, PaymentApplication, Refund, SalesOrderLine


def _invoice_paid():
    return (sum_of(PaymentApplication.objects.filter(active_q(None)), "invoice")
            + sum_of(CreditApplication.objects.filter(active_q(None)), "invoice"))


def _invoice_total():
    return sum_of(InvoiceLine.objects.all(), "invoice")


INVOICES = ListSpec("invoices", [
    Column("number", "Invoice", "number", always=True),
    Column("customer", "Customer", text("customer__name")),
    Column("date", "Date", "date"),
    Column("due", "Due", "due_date"),
    Column("total", "Total", _invoice_total(), num=True),
    Column("balance", "Balance", unless_void(_invoice_total() - _invoice_paid()), num=True),
    Column("status", "Status"),
    Column("sales_order", "Sales order", "sales_order__number", default=False),
    Column("terms", "Terms", "terms", default=False),
    Column("paid", "Amount paid", unless_void(_invoice_paid(), None), num=True, default=False),
    Column("days_overdue", "Days overdue", num=True, default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


ORDERS = ListSpec("sales_orders", [
    Column("number", "Order", "number", always=True),
    Column("customer", "Customer", text("customer__name")),
    Column("date", "Date", "date"),
    Column("status", "Status", "status"),
    Column("left", "Units left to invoice", num=True),
    Column("expected", "Expected delivery", "expected_delivery_date", default=False),
    Column("total", "Total", sum_of(SalesOrderLine.objects.annotate(amount=F("quantity") * F("price")), "order", "amount"),
           num=True, default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


PAYMENTS = ListSpec("customer_payments", [
    Column("number", "Payment", "number", always=True),
    Column("customer", "Customer", text("customer__name")),
    Column("date", "Date", "date"),
    Column("method", "Method", "method"),
    Column("amount", "Amount", "amount", num=True),
    Column("unapplied", "Unapplied", unless_void(
        F("amount") - sum_of(PaymentApplication.objects.filter(active_q(None)), "payment")
        - sum_of(Refund.objects.exclude(status="VOID"), "source_payment")), num=True),
    Column("status", "Status", "status"),
    Column("reference", "Reference", text("reference"), default=False),
    Column("deposit", "Deposit", "deposit__number", default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


def _credit_total():
    return sum_of(CreditNoteLine.objects.all(), "credit_note")


CREDIT_NOTES = ListSpec("credit_notes", [
    Column("number", "Credit note", "number", always=True),
    Column("customer", "Customer", text("customer__name")),
    Column("date", "Date", "date"),
    Column("reason", "Reason", text("reason")),
    Column("total", "Total", _credit_total(), num=True),
    Column("unapplied", "Unapplied", unless_void(
        _credit_total() - sum_of(CreditApplication.objects.filter(active_q(None)), "credit_note")
        - sum_of(Refund.objects.exclude(status="VOID"), "source_credit_note")), num=True),
    Column("write_off_of", "Write-off of", "write_off_of__number", default=False),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")


DEPOSITS = ListSpec("deposits", [
    Column("number", "Deposit", "number", always=True),
    Column("date", "Date", "date"),
    Column("bank_account", "Bank account", text("bank_account__name")),
    Column("payments", "Payments", Count("all_payments", distinct=True), num=True),
    Column("total", "Total", Sum("all_payments__amount"), num=True),
    Column("status", "Status", "status"),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")
