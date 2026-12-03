"""The reports list shown beside every report, grouped the way Zoho groups them."""
from django.urls import reverse

GROUPS = [
    ("Business overview", [
        ("profit-and-loss", "Profit and loss", "Income, cost of goods sold, and expenses for a date range."),
        ("balance-sheet", "Balance sheet", "Assets, liabilities, and equity on a date."),
        ("cash-flow", "Cash flow statement", "Where cash came from and went, by operating, investing, and financing."),
        ("order-profitability", "Order profitability", "Profit per order after stock and drop-ship cost."),
        ("cash-forecast", "Cash forecast", "Cash on hand plus what's coming in, less what's going out."),
    ]),
    ("Sales and purchases", [
        ("sales-by-customer", "Sales by customer", "Sales and credits per customer for a date range."),
        ("sales-by-item", "Sales by item", "Quantity and amount sold per item."),
        ("purchases-by-vendor", "Purchases by vendor", "Bills and vendor credits per vendor."),
        ("purchases-by-item", "Purchases by item", "Quantity and amount bought per item and expense account."),
    ]),
    ("Receivables", [
        ("ar-aging", "A/R aging", "What customers owe, by how late it is."),
        ("open-invoices", "Open invoices", "Every invoice with a balance."),
        ("unpaid-invoices", "Unpaid invoices by customer", "Each customer's unpaid invoices, aged, for collections."),
        ("customer-balances", "Customer balances", "One line per customer."),
        ("open-sales-orders", "Open sales orders", "Orders not fully invoiced."),
        ("undeposited-funds", "Undeposited funds", "Payments waiting to go to the bank."),
    ]),
    ("Payables", [
        ("ap-aging", "A/P aging", "What you owe vendors, by how late it is."),
        ("bills-due", "Bills due", "Bills coming due and overdue."),
        ("vendor-balances", "Vendor balances", "One line per vendor."),
        ("open-purchase-orders", "Open purchase orders", "Orders not fully billed."),
        ("drop-ship-awaiting-bill", "Drop shipments awaiting bill", "Drop-ship lines with no vendor bill yet."),
        ("1099-summary", "1099 summary", "Payments to 1099 vendors for a year."),
    ]),
    ("Inventory", [
        ("inventory-valuation", "Inventory valuation", "Stock on hand and its value against the books."),
        ("stock-movements", "Stock movements", "Every receipt, sale, and adjustment."),
        ("fifo-lots", "FIFO cost lot tracking", "Each receipt of one item and the sales that used it."),
        ("low-stock", "Low stock", "Items at or below their reorder point."),
        ("negative-stock", "Negative stock", "Items below zero."),
    ]),
    ("Accountant", [
        ("trial-balance", "Trial balance", "Every account's debit or credit balance."),
        ("general-ledger", "General ledger", "Every line posted to one account."),
        ("bank-register", "Bank register", "Every posted line on one bank or card account, with a running balance."),
    ]),
]

FEATURED = ["profit-and-loss", "balance-sheet", "cash-forecast", "ar-aging", "ap-aging", "order-profitability"]


# Reports without a CSV export. Every other report answers ?format=csv with what it currently shows.
NO_CSV = {"order-profitability", "cash-forecast"}


def catalog(current: str | None = None) -> list[dict]:
    return [
        {"label": label, "reports": [
            {"slug": slug, "name": name, "description": desc, "url": reverse(f"reports:{slug}"), "on": slug == current}
            for slug, name, desc in reports
        ]}
        for label, reports in GROUPS
    ]


def featured() -> list[dict]:
    flat = {r["slug"]: r for g in catalog() for r in g["reports"]}
    return [flat[s] for s in FEATURED]
