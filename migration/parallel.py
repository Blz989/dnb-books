"""Parallel month check: Zoho and DNB Books side by side for one month.

Document numbers differ between the two systems during the parallel month, so documents are paired by party, date,
and amount (bills also by the vendor's invoice number). The document check reads documents on purpose, like the
import tie-out's document counts; the report check reads posted ledger lines and the existing report functions."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.urls import reverse

from migration.zoho import mapping

ZERO = Decimal("0.00")
NEAR_DAYS = 7

KINDS = ("invoices", "bills", "customer_payments", "vendor_payments", "credit_notes", "vendor_credits")
LABELS = {
    "invoices": "Invoices", "bills": "Bills", "customer_payments": "Customer payments",
    "vendor_payments": "Vendor payments", "credit_notes": "Credit notes", "vendor_credits": "Vendor credits",
}

MATCH, DATE_DIFFERS, AMOUNT_DIFFERS = "Match", "Date differs", "Amount differs"
ONLY_ZOHO, ONLY_DNB = "Only in Zoho", "Only in DNB Books"


@dataclass
class Doc:
    party: str
    number: str
    date: date
    amount: Decimal
    ref: str = ""  # bills: the vendor's invoice number (Zoho's Bill Number)
    url: str = field(default="", compare=False)


@dataclass
class Pair:
    kind: str
    zoho: Doc | None
    dnb: Doc | None
    result: str

    @property
    def party(self) -> str:
        return (self.zoho or self.dnb).party

    @property
    def sort_key(self):
        d = self.zoho or self.dnb
        return (d.date, _key(d.party), self.dnb.number if self.dnb else "", self.zoho.number if self.zoho else "")


@dataclass
class KindResult:
    kind: str
    pairs: list[Pair]
    zoho_count: int
    zoho_total: Decimal
    dnb_count: int
    dnb_total: Decimal

    @property
    def label(self) -> str:
        return LABELS[self.kind]

    @property
    def difference(self) -> Decimal:
        return self.zoho_total - self.dnb_total

    @property
    def exceptions(self) -> list[Pair]:
        return [p for p in self.pairs if p.result != MATCH]

    @property
    def matched(self) -> int:
        return sum(1 for p in self.pairs if p.result == MATCH)


def _key(text: str) -> str:
    return " ".join((text or "").split()).casefold()


# ---- Zoho's side ----
# kind -> (ID column, number column, date column, party column, amount column, status column or "")
ZOHO_COLUMNS = {
    "invoices": ("Invoice ID", "Invoice Number", "Invoice Date", "Customer Name", "Total", "Invoice Status"),
    "bills": ("Bill ID", "Bill Number", "Bill Date", "Vendor Name", "Total", "Bill Status"),
    "customer_payments": ("CustomerPayment ID", "Payment Number", "Date", "Customer Name", "Amount", ""),
    "vendor_payments": ("VendorPayment ID", "Payment Number", "Date", "Vendor Name", "Amount", ""),
    "credit_notes": ("CreditNotes ID", "Credit Note Number", "Credit Note Date", "Customer Name", "Total", ""),
    "vendor_credits": ("Vendor Credit ID", "Vendor Credit Number", "Vendor Credit Date", "Vendor Name", "Total", ""),
}


def zoho_docs(export, kind: str, start: date, end: date) -> list[Doc]:
    id_col, number_col, date_col, party_col, amount_col, status_col = ZOHO_COLUMNS[kind]
    seen, docs = set(), []
    for row in export.files.get(kind, []):
        zid = row[id_col]
        if zid in seen:
            continue
        seen.add(zid)
        day = date.fromisoformat(row[date_col].strip())
        if not (start <= day <= end):
            continue
        if status_col and row.get(status_col, "").strip().lower() == "void":
            continue
        number = row[number_col].strip()
        docs.append(Doc(party=row[party_col].strip(), number=number, date=day, amount=mapping.money(row[amount_col]),
                        ref=number if kind == "bills" else ""))
    return docs


# ---- DNB's side ----
def _dnb_sources():
    from purchasing import balances as pb
    from purchasing.models import Bill, VendorCredit, VendorPayment
    from sales import balances as sb
    from sales.models import CreditNote, Invoice, Payment

    # kind -> (queryset, party attribute, amount function, detail URL name, prefetch)
    return {
        "invoices": (Invoice.objects.filter(deleted_at__isnull=True), "customer", sb.invoice_total,
                     "sales:invoice-detail", ("lines",)),
        "bills": (Bill.objects.filter(deleted_at__isnull=True), "vendor", pb.bill_total,
                  "purchasing:bill-detail", ("item_lines", "expense_lines")),
        "customer_payments": (Payment.objects.all(), "customer", lambda p: p.amount, "sales:payment-detail", ()),
        "vendor_payments": (VendorPayment.objects.all(), "vendor", lambda p: p.amount,
                            "purchasing:payment-detail", ()),
        "credit_notes": (CreditNote.objects.all(), "customer", sb.credit_total, "sales:credit-detail", ("lines",)),
        "vendor_credits": (VendorCredit.objects.all(), "vendor", pb.credit_total, "purchasing:credit-detail",
                           ("lines",)),
    }


def dnb_docs(kind: str, start: date, end: date) -> list[Doc]:
    from sales.models import DocStatus

    queryset, party, amount_of, url_name, prefetch = _dnb_sources()[kind]
    rows = (queryset.filter(date__gte=start, date__lte=end).exclude(status=DocStatus.VOID)
            .select_related(party).prefetch_related(*prefetch).order_by("date", "number"))
    return [
        Doc(party=getattr(obj, party).name, number=obj.number, date=obj.date, amount=amount_of(obj),
            ref=obj.vendor_invoice_number if kind == "bills" else "",
            url=reverse(url_name, kwargs={"number": obj.number}))
        for obj in rows
    ]


# ---- pairing ----
def _order(d: Doc):
    return (d.date, d.number)


def _result(z: Doc, d: Doc) -> str:
    if z.amount != d.amount:
        return AMOUNT_DIFFERS
    return MATCH if z.date == d.date else DATE_DIFFERS


def pair(kind: str, zoho: list[Doc], dnb: list[Doc]) -> list[Pair]:
    """Pairs within one party, each document used once, in passes (spec 1.2)."""
    left_z = sorted(zoho, key=_order)
    left_d = sorted(dnb, key=_order)
    pairs: list[Pair] = []

    def run(fits, result=None):
        for z in list(left_z):
            for d in left_d:
                if _key(z.party) == _key(d.party) and fits(z, d):
                    pairs.append(Pair(kind, z, d, result or _result(z, d)))
                    left_z.remove(z)
                    left_d.remove(d)
                    break

    if kind == "bills":
        run(lambda z, d: bool(_key(z.ref)) and _key(z.ref) == _key(d.ref))
    run(lambda z, d: z.date == d.date and z.amount == d.amount, MATCH)
    run(lambda z, d: z.amount == d.amount and abs((z.date - d.date).days) <= NEAR_DAYS, DATE_DIFFERS)
    run(lambda z, d: z.date == d.date, AMOUNT_DIFFERS)
    pairs += [Pair(kind, z, None, ONLY_ZOHO) for z in left_z]
    pairs += [Pair(kind, None, d, ONLY_DNB) for d in left_d]
    return sorted(pairs, key=lambda p: p.sort_key)


def document_check(export, start: date, end: date) -> list[KindResult]:
    out = []
    for kind in KINDS:
        zoho, dnb = zoho_docs(export, kind, start, end), dnb_docs(kind, start, end)
        out.append(KindResult(
            kind=kind, pairs=pair(kind, zoho, dnb),
            zoho_count=len(zoho), zoho_total=sum((d.amount for d in zoho), ZERO),
            dnb_count=len(dnb), dnb_total=sum((d.amount for d in dnb), ZERO)))
    return out


# ---- report check ----
REPORT_CHECKS = (
    ("trial_balance", "Trial balance"), ("profit_and_loss", "Profit and loss"), ("ar_aging", "A/R aging"),
    ("ap_aging", "A/P aging"), ("inventory_summary", "Inventory quantities"),
    ("inventory_valuation", "Inventory values"),
)
NOT_IN_CHART = "Not in DNB Books' chart of accounts"


def _plan():
    from ledger.models import Account
    from migration.zoho.mapping import AccountPlan

    return [AccountPlan(name=a.name, number=a.number, type=a.type, subtype=a.subtype, is_active=a.is_active)
            for a in Account.objects.all()]


def _stock(rows, as_of: date, role: str) -> list:
    from items.models import Item, ItemType
    from items.reports import inventory_valuation
    from migration.tieout import Diff

    ours = {r.item.sku: (Decimal(r.quantity) if role == "quantity" else r.value)
            for r in inventory_valuation(as_of).rows}
    zero = Decimal("0") if role == "quantity" else ZERO
    zoho = {r["sku"]: Decimal(r[role]) for r in rows}
    diffs = []
    for sku in Item.objects.filter(item_type=ItemType.STOCK).order_by("sku").values_list("sku", flat=True):
        mine, theirs = ours.get(sku, zero), zoho.pop(sku, zero)
        if mine or theirs:  # zero on both sides is left out
            diffs.append(Diff(sku, mine, theirs))
    diffs.extend(Diff(sku, zero, amount, "No such item") for sku, amount in zoho.items() if amount)
    return diffs


def report_check(start: date, end: date, reports: dict, file_names: dict | None = None) -> list:
    """reports: kind -> rows from zoho_reports.read_report (a missing kind reads "Not provided")."""
    from migration import tieout
    from migration.zoho_reports import aging_total, normalized
    from purchasing.reports import ap_aging
    from sales.reports import ar_aging

    file_names = file_names or {}
    checks = []
    for kind, name in REPORT_CHECKS:
        rows = reports.get(kind)
        if rows is None:
            checks.append(tieout._check(name, None))
            continue
        rows = normalized(kind, rows, file_names.get(kind, f"{kind}.csv"))
        if kind == "trial_balance":
            diffs = tieout._trial_balance(rows, _plan(), end, missing_note=NOT_IN_CHART)
        elif kind == "profit_and_loss":
            diffs = tieout._profit_and_loss(rows, _plan(), start=start, end=end)
        elif kind == "ar_aging":
            diffs = [tieout.Diff("Total", ar_aging(end).totals.total, aging_total(rows))]
        elif kind == "ap_aging":
            diffs = [tieout.Diff("Total", ap_aging(end).totals.total, aging_total(rows))]
        else:
            diffs = _stock(rows, end, "quantity" if kind == "inventory_summary" else "value")
        checks.append(tieout._check(name, diffs))
    return checks


# ---- saved result ----
def _doc_json(d: Doc | None):
    if d is None:
        return None
    return {"number": d.number, "date": d.date.isoformat(), "amount": str(d.amount), "url": d.url}


def build_result(start: date, end: date, documents: list[KindResult], checks: list, files: dict) -> dict:
    """What a ParallelCheck keeps: every figure as text, so the page and its PDF read the same thing later."""
    return {
        "start": start.isoformat(), "end": end.isoformat(), "files": files,
        "documents": [{
            "kind": k.kind, "label": k.label, "zoho_count": k.zoho_count, "zoho_total": str(k.zoho_total),
            "dnb_count": k.dnb_count, "dnb_total": str(k.dnb_total), "difference": str(k.difference),
            "matched": k.matched,
            "exceptions": [{"party": p.party, "result": p.result, "zoho": _doc_json(p.zoho), "dnb": _doc_json(p.dnb)}
                           for p in k.exceptions],
        } for k in documents],
        "reports": [{
            "name": c.name, "provided": c.provided, "passed": c.passed, "failing": c.failing,
            "rows": [{"label": r.label, "ours": str(r.ours), "zoho": str(r.zoho), "difference": str(r.difference),
                      "note": r.note, "matches": r.matches} for r in c.rows],
        } for c in checks],
    }


def status_of(result: dict) -> str:
    """passed: every report provided and matching, every document an exact match; differences: anything differs;
    incomplete: nothing differs but a report is missing."""
    differs = any(d["exceptions"] for d in result["documents"]) or any(
        r["provided"] and not r["passed"] for r in result["reports"])
    if differs:
        return "differences"
    if all(r["provided"] for r in result["reports"]):
        return "passed"
    return "incomplete"
