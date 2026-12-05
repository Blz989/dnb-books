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


def test_header_found_by_chosen_column_when_no_known_name():
    data = csv_bytes("Inventory Summary", "Item,Stock", "WID-A,3")
    rows = read_report("inventory_summary", data, "inventory.csv", chosen={"sku": "Item", "quantity": "Stock"})
    assert rows == [{"sku": "WID-A", "quantity": "3"}]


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
