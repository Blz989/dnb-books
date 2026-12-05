"""Parallel month check: reading Zoho's report CSVs (Task 1) and comparing them with the books (Task 3)."""
from decimal import Decimal as D

import pytest

from migration import zoho_reports
from migration.zoho_reports import MissingColumns, aging_total, read_report, report_money


def csv_bytes(*lines: str) -> bytes:
    return ("﻿" + "\n".join(lines) + "\n").encode("utf-8")


# ---- Task 1: reading ----
def test_title_rows_above_the_header_and_total_rows_are_skipped():
    data = csv_bytes(
        "DNB Inc",
        "Trial Balance",
        "As of 30 Nov 2026",
        "",
        "Account,Account Code,Net Debit,Net Credit",
        "Assets,,,",
        "BUS COMPLETE CHK,,\"1,250.00\",",
        "Accounts Payable,,,300.00",
        "Total for Assets,,1250.00,",
        "Total,,1250.00,300.00",
    )
    rows = read_report("trial_balance", data, "tb.csv")
    # "Assets" is a section heading with no amounts, so it is skipped too.
    assert rows == [
        {"account": "BUS COMPLETE CHK", "debit": "1,250.00", "credit": ""},
        {"account": "Accounts Payable", "debit": "", "credit": "300.00"},
    ]


def test_column_names_ignore_case_and_spaces():
    data = csv_bytes(" SKU ,item name,QUANTITY ON HAND", "WID-A,Blue Widget,12")
    assert read_report("inventory_summary", data, "inv.csv") == [{"sku": "WID-A", "quantity": "12"}]


def test_each_synonym_is_accepted():
    for header in ("Value", "Inventory Asset Value", "Closing Value", "Asset Value"):
        data = csv_bytes(f"SKU,{header}", "WID-A,10.00")
        assert read_report("inventory_valuation", data, "v.csv") == [{"sku": "WID-A", "value": "10.00"}]


def test_missing_column_lists_what_was_found():
    data = csv_bytes("Item,Stock", "WID-A,3")
    with pytest.raises(MissingColumns) as exc:
        read_report("inventory_summary", data, "inventory.csv")
    err = exc.value
    assert err.missing == ["sku", "quantity"]
    assert err.found == ["Item", "Stock"]
    assert str(err) == "Couldn't read inventory.csv: there is no SKU column. Columns found: Item, Stock."


def test_chosen_columns_are_used():
    data = csv_bytes("Item,Stock", "WID-A,3", "Total,3")
    rows = read_report("inventory_summary", data, "inventory.csv", chosen={"sku": "Item", "quantity": "Stock"})
    assert rows == [{"sku": "WID-A", "quantity": "3"}]


def test_a_chosen_column_that_is_not_in_the_file_is_still_missing():
    data = csv_bytes("Item,Stock", "WID-A,3")
    with pytest.raises(MissingColumns) as exc:
        read_report("inventory_summary", data, "inventory.csv", chosen={"sku": "Code", "quantity": "Stock"})
    assert exc.value.missing == ["sku"]


def test_a_remembered_choice_does_not_block_the_usual_names():
    data = csv_bytes("SKU,Quantity On Hand", "WID-A,3")
    rows = read_report("inventory_summary", data, "inventory.csv", chosen={"sku": "Item Code", "quantity": "Stock"})
    assert rows == [{"sku": "WID-A", "quantity": "3"}]


def test_header_found_by_chosen_column_when_no_known_name():
    data = csv_bytes("Inventory Summary", "Item,Stock", "WID-A,3")
    rows = read_report("inventory_summary", data, "inventory.csv", chosen={"sku": "Item", "quantity": "Stock"})
    assert rows == [{"sku": "WID-A", "quantity": "3"}]


def test_title_rows_are_not_offered_as_columns():
    data = csv_bytes("Inventory Summary", "", "Item Name,Item Code,Stock", 'PVC elbow 1/2",ELB-12,600')
    with pytest.raises(MissingColumns) as exc:
        read_report("inventory_summary", data, "inventory.csv")
    assert exc.value.found == ["Item Name", "Item Code", "Stock"]


def test_empty_file_reports_no_columns():
    with pytest.raises(MissingColumns) as exc:
        read_report("ar_aging", b"", "ar.csv")
    assert exc.value.found == []
    assert str(exc.value) == "Couldn't read ar.csv: there is no Total column. Columns found: none."


def test_aging_total_prefers_the_total_row():
    data = csv_bytes("Customer Name,Current,1-15 Days,Total", "Acme,100.00,0,100.00", "Birch,50.00,0,50.00",
                     "Total,150.00,0,150.00")
    rows = read_report("ar_aging", data, "ar.csv")
    assert [r["label"] for r in rows] == ["Acme", "Birch", "Total"]
    assert aging_total(rows) == D("150.00")


def test_aging_total_sums_rows_when_there_is_no_total_row():
    data = csv_bytes("Vendor Name,Balance Due", "Pioneer,\"1,000.00\"", "Summit,25.50")
    assert aging_total(read_report("ap_aging", data, "ap.csv")) == D("1025.50")


def test_report_money_reads_zoho_formats():
    assert report_money("1,234.50") == D("1234.50")
    assert report_money("$1,234.50") == D("1234.50")
    assert report_money("(75.00)") == D("-75.00")
    assert report_money("-75") == D("-75.00")
    assert report_money("USD 9.99") == D("9.99")
    assert report_money("") == D("0.00")
    assert report_money("-") == D("0.00")
    with pytest.raises(ValueError):
        report_money("n/a")


def test_every_report_kind_has_a_label():
    assert set(zoho_reports.REPORTS) == {
        "trial_balance", "profit_and_loss", "ar_aging", "ap_aging", "inventory_summary", "inventory_valuation",
    }
    assert zoho_reports.REPORTS["trial_balance"].label == "Trial balance"


# ---- Task 3: comparing with the books ----
from datetime import date  # noqa: E402

from items.models import MovementKind  # noqa: E402
from items.stock import StockLine, record_movements  # noqa: E402
from ledger.posting import LineSpec, post_entry  # noqa: E402
from migration.parallel import report_check  # noqa: E402
from migration.zoho_reports import ReportError  # noqa: E402

NOV_START, NOV_END = date(2026, 11, 1), date(2026, 11, 30)


def checks_by_name(checks):
    return {c.name: c for c in checks}


@pytest.fixture
def november(admin_user, cash, equity, revenue, expense):
    post_entry(date=date(2026, 10, 15), user=admin_user, memo="Opening",
               lines=[LineSpec(cash, debit=D("1000.00")), LineSpec(equity, credit=D("1000.00"))])
    post_entry(date=date(2026, 10, 20), user=admin_user, memo="October sale",
               lines=[LineSpec(cash, debit=D("70.00")), LineSpec(revenue, credit=D("70.00"))])
    post_entry(date=date(2026, 11, 10), user=admin_user, memo="November sale",
               lines=[LineSpec(cash, debit=D("200.00")), LineSpec(revenue, credit=D("200.00"))])
    post_entry(date=date(2026, 11, 12), user=admin_user, memo="November cost",
               lines=[LineSpec(expense, debit=D("50.00")), LineSpec(cash, credit=D("50.00"))])
    post_entry(date=date(2026, 12, 2), user=admin_user, memo="December sale",
               lines=[LineSpec(cash, debit=D("999.00")), LineSpec(revenue, credit=D("999.00"))])


def report(kind, *lines):
    return read_report(kind, csv_bytes(*lines), f"{kind}.csv")


def test_trial_balance_as_of_month_end(november, cash, revenue):
    tb = report("trial_balance", "Account,Net Debit,Net Credit", "Cash,\"$1,220.00\",", f"{revenue.name},,270.00")
    check = checks_by_name(report_check(NOV_START, NOV_END, {"trial_balance": tb}))["Trial balance"]
    assert check.passed  # income left out on both sides (the tie-out's rule)
    assert [(r.label, r.ours, r.zoho) for r in check.rows] == [("Cash", D("1220.00"), D("1220.00"))]


def test_trial_balance_difference_and_unknown_account(november):
    tb = report("trial_balance", "Account,Debit,Credit", "Cash,1200.00,", "Petty Cash,15.00,")
    check = checks_by_name(report_check(NOV_START, NOV_END, {"trial_balance": tb}))["Trial balance"]
    assert not check.passed
    rows = {r.label: r for r in check.rows}
    assert rows["Cash"].difference == D("-20.00")
    assert (rows["Petty Cash"].ours, rows["Petty Cash"].note) == (D("0.00"), "Not in DNB Books' chart of accounts")


def test_profit_and_loss_for_the_month_only(november, revenue, expense):
    pl = report("profit_and_loss", "Profit and Loss", "Account,Total", "Operating Income,", f"{revenue.name},200.00",
                "Total for Operating Income,200.00", "Gross Profit,200.00", f"{expense.name},50.00",
                "Operating Profit,150.00", "Net Profit/Loss,150.00")
    check = checks_by_name(report_check(NOV_START, NOV_END, {"profit_and_loss": pl}))["Profit and loss"]
    assert check.passed, [(r.label, r.ours, r.zoho, r.note) for r in check.rows]
    assert {r.label for r in check.rows} == {revenue.name, expense.name, "Net income"}


def test_profit_and_loss_net_income_differs(november, revenue, expense):
    pl = report("profit_and_loss", "Account,Amount", f"{revenue.name},210.00", f"{expense.name},50.00",
                "Net Profit/Loss,160.00")
    check = checks_by_name(report_check(NOV_START, NOV_END, {"profit_and_loss": pl}))["Profit and loss"]
    rows = {r.label: r for r in check.rows}
    assert not check.passed
    assert (rows["Net income"].ours, rows["Net income"].zoho) == (D("150.00"), D("160.00"))


def test_aging_totals(admin_user, sales_settings, purchasing_settings, customer, vendor, expense):
    from purchasing.posting.bills import BillExpenseSpec, create_bill
    from sales.posting.receipts import CreditLineSpec, create_credit_note

    create_bill(vendor=vendor, date=date(2026, 11, 3), vendor_invoice_number="V-1", user=admin_user,
                expense_lines=[BillExpenseSpec(expense, D("400.00"))])
    create_credit_note(customer=customer, date=date(2026, 11, 4), user=admin_user, reason="Goodwill",
                       lines=[CreditLineSpec("Goodwill", D("25.00"))])
    ar = report("ar_aging", "Customer Name,Total", "Acme Builders,(25.00)", "Total,(25.00)")
    ap = report("ap_aging", "Vendor Name,Balance Due", "Acme Supply,410.00")
    checks = checks_by_name(report_check(NOV_START, NOV_END, {"ar_aging": ar, "ap_aging": ap}))
    assert checks["A/R aging"].rows[0].ours == checks["A/R aging"].rows[0].zoho == D("-25.00")
    assert checks["A/R aging"].passed
    assert (checks["A/P aging"].rows[0].ours, checks["A/P aging"].rows[0].zoho) == (D("400.00"), D("410.00"))
    assert not checks["A/P aging"].passed


def test_inventory_as_of_month_end(inv_settings, admin_user, make_item):
    a = make_item("WID-A")
    make_item("WID-B")
    record_movements(kind=MovementKind.ADJUSTMENT, date=date(2026, 11, 5), user=admin_user,
                     lines=[StockLine(a, 10, unit_cost=D("2.00"))])
    record_movements(kind=MovementKind.ADJUSTMENT, date=date(2026, 12, 5), user=admin_user,
                     lines=[StockLine(a, 5, unit_cost=D("2.00"))])
    qty = report("inventory_summary", "Item Name,SKU,Quantity On Hand", "Blue,WID-A,10", "Red,WID-B,0",
                 "Ghost,GHOST,3")
    value = report("inventory_valuation", "Item Name,SKU,Inventory Asset Value", "Blue,WID-A,20.00")
    checks = checks_by_name(report_check(NOV_START, NOV_END, {"inventory_summary": qty, "inventory_valuation": value}))
    q = {r.label: r for r in checks["Inventory quantities"].rows}
    assert (q["WID-A"].ours, q["WID-A"].zoho) == (D("10"), D("10"))
    assert (q["GHOST"].ours, q["GHOST"].note) == (D("0"), "No such item")
    assert "WID-B" not in q  # zero on both sides
    assert checks["Inventory values"].passed
    assert not checks["Inventory quantities"].passed


def test_missing_reports_are_not_provided(db):
    checks = report_check(NOV_START, NOV_END, {})
    assert [c.name for c in checks] == [
        "Trial balance", "Profit and loss", "A/R aging", "A/P aging", "Inventory quantities", "Inventory values"]
    assert all(not c.provided and not c.passed for c in checks)


def test_an_amount_that_cannot_be_read_names_the_file(november):
    tb = report("trial_balance", "Account,Debit,Credit", "Cash,lots,")
    with pytest.raises(ReportError) as exc:
        report_check(NOV_START, NOV_END, {"trial_balance": tb}, file_names={"trial_balance": "TB Nov.csv"})
    assert str(exc.value) == "Couldn't read TB Nov.csv: 'lots' isn't an amount."
