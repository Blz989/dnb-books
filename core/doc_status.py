"""One status for invoices and bills, shared by lists, headers, and order pages."""
from datetime import date
from decimal import Decimal

# label -> CSS classes of its tag
TAGS = {"Void": "tag void", "Overdue": "tag overdue", "Paid": "tag ns", "Open": "tag"}


def doc_status(status: str, balance: Decimal, due_date: date, today: date) -> str:
    if status == "VOID":
        return "Void"
    if balance <= 0:
        return "Paid"
    if due_date < today:
        return "Overdue"
    return "Open"
