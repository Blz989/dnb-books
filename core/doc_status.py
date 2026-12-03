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


# The Status filter on the Invoices and Bills lists: (value, label).
STATUS_FILTERS = [("", "All"), ("open", "Open"), ("overdue", "Overdue"), ("paid", "Paid"), ("void", "Void")]


def status_choice(params) -> str:
    """The Status filter from the query string. Old links keep working: overdue=1, unpaid=1, status=OPEN or VOID."""
    if params.get("overdue") == "1":
        return "overdue"
    choice = params.get("status", "").lower()
    if choice and choice in {v for v, _ in STATUS_FILTERS}:
        return choice
    return "open" if params.get("unpaid") == "1" else ""


def filter_by_status(choice: str, everything, with_balance, tolerance, today: date):
    """Narrow a list. `with_balance` is the same documents annotated with `_gap` (the SQL balance) by
    sales.balances.nonzero: not void, balance not zero."""
    if choice == "void":
        return everything.filter(status="VOID")
    if choice == "paid":
        return everything.exclude(status="VOID").exclude(pk__in=with_balance.values("pk"))
    if choice in ("open", "overdue"):
        rows = with_balance.filter(_gap__gt=tolerance)
        return rows.filter(due_date__lt=today) if choice == "overdue" else rows
    return everything
