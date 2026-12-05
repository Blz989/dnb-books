"""Reads the report CSVs Zoho exports (trial balance, P&L, agings, inventory) for the parallel month check.

Zoho puts title rows above the header and total rows below the data. The header is the first row holding a known
column name; rows are returned keyed by role ("account", "debit", ...). Heading rows with no amounts and total rows
are skipped, except on the agings, whose "Total" row is the report total."""
import csv
import io
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")

ROLE_LABELS = {
    "account": "Account", "debit": "Debit", "credit": "Credit", "amount": "Amount", "total": "Total",
    "sku": "SKU", "quantity": "Quantity", "value": "Value",
}


@dataclass(frozen=True)
class ReportSpec:
    label: str
    columns: dict[str, tuple[str, ...]]  # role -> accepted column names, in the order they are tried
    keep_totals: bool = False  # agings: the "Total" row is kept as the report total
    amounts: tuple[str, ...] = field(default=())  # roles that must not all be empty for a row to count


REPORTS: dict[str, ReportSpec] = {
    "trial_balance": ReportSpec(
        "Trial balance",
        {"account": ("Account", "Account Name"), "debit": ("Debit", "Net Debit"), "credit": ("Credit", "Net Credit")},
        amounts=("debit", "credit")),
    "profit_and_loss": ReportSpec(
        "Profit and loss", {"account": ("Account", "Account Name"), "amount": ("Amount", "Total")},
        amounts=("amount",)),
    "ar_aging": ReportSpec("A/R aging", {"total": ("Total", "Balance Due")}, keep_totals=True, amounts=("total",)),
    "ap_aging": ReportSpec("A/P aging", {"total": ("Total", "Balance Due")}, keep_totals=True, amounts=("total",)),
    "inventory_summary": ReportSpec(
        "Inventory summary",
        {"sku": ("SKU",), "quantity": ("Quantity", "Quantity On Hand", "Stock On Hand", "Closing Stock")},
        amounts=("quantity",)),
    "inventory_valuation": ReportSpec(
        "Inventory valuation",
        {"sku": ("SKU",), "value": ("Value", "Inventory Asset Value", "Closing Value", "Asset Value")},
        amounts=("value",)),
}


class MissingColumns(Exception):
    def __init__(self, file_name: str, missing: list[str], found: list[str]):
        self.file_name, self.missing, self.found = file_name, missing, found
        columns = ", ".join(found) if found else "none"
        super().__init__(
            f"Couldn't read {file_name}: there is no {ROLE_LABELS[missing[0]]} column. Columns found: {columns}.")


def _key(text: str) -> str:
    return " ".join((text or "").split()).casefold()


def _is_total(label: str) -> bool:
    key = _key(label)
    return key == "total" or key.startswith("total for")


def _find(header: list[str], spec: ReportSpec, chosen: dict[str, str]) -> dict[str, int]:
    keys = [_key(h) for h in header]
    found = {}
    for role, names in spec.columns.items():
        # A remembered choice is tried first; the usual names still work for a file that has them.
        wanted = ([chosen[role]] if chosen.get(role) else []) + list(names)
        for name in wanted:
            if _key(name) in keys:
                found[role] = keys.index(_key(name))
                break
    return found


def read_report(kind: str, data: bytes, file_name: str, chosen: dict[str, str] | None = None) -> list[dict[str, str]]:
    spec = REPORTS[kind]
    chosen = chosen or {}
    lines = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    header_at, columns = None, {}
    for n, line in enumerate(lines):
        found = _find(line, spec, chosen)
        if found:
            header_at, columns = n, found
            break
    if header_at is None:
        # No known heading: the header is the first row as wide as the widest near the top (title rows are
        # narrower, and the data rows come after it).
        def width(line):
            return sum(1 for c in line if c.strip())

        top = [line for line in lines[:20] if width(line)]
        most = max((width(line) for line in top), default=0)
        header = next((line for line in top if width(line) == most), [])
        raise MissingColumns(file_name, list(spec.columns), [c.strip() for c in header if c.strip()])
    header = lines[header_at]
    missing = [role for role in spec.columns if role not in columns]
    if missing:
        raise MissingColumns(file_name, missing, [c.strip() for c in header if c.strip()])
    rows = []
    for line in lines[header_at + 1:]:
        cells = [c.strip() for c in line]
        label = cells[0] if cells else ""
        if not label:
            continue
        if _is_total(label) and not spec.keep_totals:
            continue
        row = {role: (cells[i] if i < len(cells) else "") for role, i in columns.items()}
        if spec.amounts and not any(row[r] for r in spec.amounts):
            continue
        if spec.keep_totals:
            row["label"] = label
        rows.append(row)
    return rows


def report_money(text: str) -> Decimal:
    """Amounts as Zoho's reports show them: "1,234.50", "$1,234.50", "(75.00)", "USD 9.99", "-" for zero."""
    cleaned = (text or "").replace(",", "").replace("$", "").strip()
    cleaned = re.sub(r"^[A-Za-z]{3}\s+", "", cleaned)
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1].strip()
    if cleaned in ("", "-"):
        return Decimal("0.00")
    try:
        value = Decimal(cleaned).quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError(f"'{text}' isn't an amount.") from None
    return -value if negative else value


def aging_total(rows: list[dict[str, str]]) -> Decimal:
    totals = [r for r in rows if _key(r.get("label", "")) == "total"]
    if totals:
        return report_money(totals[-1]["total"])
    return sum((report_money(r["total"]) for r in rows if not _is_total(r.get("label", ""))), Decimal("0.00"))


class ReportError(Exception):
    """A report file that can't be used, with the message shown on the form."""


# Profit and loss rows Zoho works out itself: the subtotals are skipped, and its net line is the net income.
PL_SUBTOTALS = {"gross profit", "operating profit"}
PL_NET = {"net profit/loss", "net profit", "net loss", "net income"}


def normalized(kind: str, rows: list[dict[str, str]], file_name: str) -> list[dict[str, str]]:
    """Rows with plain amounts ("1234.50") the import tie-out's comparisons can read."""
    spec = REPORTS[kind]
    out = []
    for row in rows:
        row = dict(row)
        if kind == "profit_and_loss":
            label = _key(row["account"])
            if label in PL_SUBTOTALS:
                continue
            if label in PL_NET:
                row["account"] = "Net income"
        for role in spec.amounts:
            if role == "quantity":
                text = (row[role] or "").replace(",", "").strip() or "0"
                try:
                    row[role] = str(Decimal(text))
                except InvalidOperation:
                    raise ReportError(f"Couldn't read {file_name}: '{row[role]}' isn't an amount.") from None
                continue
            try:
                row[role] = str(report_money(row[role]))
            except ValueError as exc:
                raise ReportError(f"Couldn't read {file_name}: {exc}") from None
        out.append(row)
    return out
