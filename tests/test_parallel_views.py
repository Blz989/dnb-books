"""Parallel month check screens (Task 4)."""
import csv
import io
import zipfile
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils.html import escape

from items.models import ItemType
from migration import views as parallel_views
from migration.models import ParallelCheck, ReportColumns
from migration.zoho.reader import FILES, ID_COLUMNS, REQUIRED
from sales.posting.invoices import InvoiceLineSpec, create_invoice

URL_NEW = "/books/parallel/new/"
URL_LIST = "/books/parallel/"


def _csv(short, rows):
    cols = [c for c in (ID_COLUMNS[short], *REQUIRED[short]) if c]
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=cols)
    w.writeheader()
    for row in rows:
        w.writerow({c: row.get(c, "") for c in cols})
    return out.getvalue().encode("utf-8-sig")


def backup_zip(invoices=()) -> bytes:
    """A Zoho backup zip: the four files the reader needs (headers only) and the invoices given."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for short in ("accounts", "items", "customers", "vendors"):
            z.writestr(f"Zoho/{FILES[short]}", _csv(short, []))
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as zi:
            zi.writestr("Invoice00.csv", _csv("invoices", list(invoices)))
        z.writestr(f"Zoho/{FILES['invoices']}", inner.getvalue())
    return buf.getvalue()


def upload(name, data):
    return SimpleUploadedFile(name, data)


REPORTS_OK = {
    "trial_balance": b"Account,Debit,Credit\n",
    "profit_and_loss": b"Account,Amount\n",
    "ar_aging": b"Customer Name,Total\nTotal,0.00\n",
    "ap_aging": b"Vendor Name,Total\nTotal,0.00\n",
    "inventory_summary": b"SKU,Quantity\n",
    "inventory_valuation": b"SKU,Value\n",
}


@pytest.fixture
def admin(admin_user):
    c = Client()
    c.force_login(admin_user)
    return c


@pytest.fixture
def books(inv_settings, sales_settings, purchasing_settings, make_item):
    return make_item("SVC", item_type=ItemType.NON_STOCK, costing_method="", cogs_account=None,
                     inventory_account=None)


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr(parallel_views, "_today", lambda: date(2026, 12, 5))


def post(client, month="2026-11", zip_bytes=None, reports=None, **extra):
    data = {"month": month, **extra}
    if zip_bytes is not None:
        data["zoho_zip"] = upload("backup.zip", zip_bytes)
    for kind, body in (reports or {}).items():
        data[kind] = upload(f"{kind}.csv", body)
    return client.post(URL_NEW, data)


def test_standard_users_are_refused(standard_user):
    c = Client()
    c.force_login(standard_user)
    assert c.get(URL_LIST).status_code == 403
    assert c.get(URL_NEW).status_code == 403


def test_empty_list(admin, today):
    r = admin.get(URL_LIST)
    assert r.status_code == 200
    assert "No parallel month check yet." in r.content.decode()


def test_form_defaults_to_last_month_and_offers_only_ended_months(admin, today):
    html = admin.get(URL_NEW).content.decode()
    assert '<option value="2026-11" selected>November 2026</option>' in html
    assert 'value="2026-12"' not in html


def test_month_not_ended_is_refused(admin, today, books):
    r = post(admin, month="2026-12", zip_bytes=backup_zip())
    assert r.status_code == 200
    assert "Pick a month that has ended." in r.content.decode()
    assert not ParallelCheck.objects.exists()


def test_zip_is_required(admin, today, books):
    r = post(admin)
    assert "Choose the Zoho backup zip." in r.content.decode()


def test_not_a_zip_is_refused(admin, today, books):
    r = post(admin, zip_bytes=b"not a zip")
    assert escape("This file isn't a Zoho backup zip. It needs Invoice.zip, Bill.csv, and the other files from Zoho's "
                  "Backup your data.") in r.content.decode()
    assert not ParallelCheck.objects.exists()


def test_a_full_run_saves_the_check_and_opens_it(admin, admin_user, today, books, customer):
    inv = create_invoice(customer=customer, date=date(2026, 11, 3), user=admin_user,
                         lines=[InvoiceLineSpec(books, 1, D("100.00"))])
    zoho = backup_zip([{"Invoice ID": "1", "Invoice Number": "INV-9001", "Invoice Date": "2026-11-03",
                        "Invoice Status": "Open", "Customer Name": "Acme Builders", "Total": "100.00"}])
    r = post(admin, zip_bytes=zoho, reports={
        **REPORTS_OK, "ar_aging": b"Customer Name,Total\nTotal,100.00\n",
        "trial_balance": b"Account,Debit,Credit\nAccounts Receivable,100.00,\n",
        "profit_and_loss": b"Account,Amount\nSales,100.00\nNet Profit/Loss,100.00\n"})
    check = ParallelCheck.objects.get()
    assert r.status_code == 302 and r["Location"] == reverse("books:parallel-detail", args=[check.pk])
    assert check.status == "passed", check.result
    assert check.month == date(2026, 11, 1) and check.run_by == admin_user
    page = admin.get(r["Location"]).content.decode()
    assert "Passed." in page
    assert "1 match" in page
    assert inv.number not in page  # exact matches are folded


def test_differences_list_each_document(admin, admin_user, today, books, customer):
    inv = create_invoice(customer=customer, date=date(2026, 11, 3), user=admin_user,
                         lines=[InvoiceLineSpec(books, 1, D("100.00"))])
    zoho = backup_zip([{"Invoice ID": "1", "Invoice Number": "INV-9001", "Invoice Date": "2026-11-03",
                        "Invoice Status": "Open", "Customer Name": "Acme Builders", "Total": "120.00"}])
    r = post(admin, zip_bytes=zoho, reports=REPORTS_OK)
    check = ParallelCheck.objects.get()
    assert check.status == "differences"
    page = admin.get(r["Location"]).content.decode()
    assert "Amount differs" in page and "INV-9001" in page
    assert f'href="/sales/invoices/{inv.number}/"' in page


def test_missing_reports_make_it_incomplete(admin, today, books):
    post(admin, zip_bytes=backup_zip())
    check = ParallelCheck.objects.get()
    assert check.status == "incomplete"
    assert "Not provided" in admin.get(reverse("books:parallel-detail", args=[check.pk])).content.decode()


def test_missing_column_shows_dropdowns_and_remembers_the_choice(admin, today, books):
    bad = b"Inventory Summary\nItem,Stock\nWID,0\n"
    r = post(admin, zip_bytes=backup_zip(), reports={"inventory_summary": bad})
    html = r.content.decode()
    assert "Couldn&#x27;t read inventory_summary.csv: there is no SKU column. Columns found: Item, Stock." in html
    assert 'name="col_inventory_summary_sku"' in html and '<option value="Item">Item</option>' in html
    assert not ParallelCheck.objects.exists()
    # Run again with the choices and no new files: the stored uploads are used.
    r = admin.post(URL_NEW, {"month": "2026-11", "col_inventory_summary_sku": "Item",
                             "col_inventory_summary_quantity": "Stock"})
    assert r.status_code == 302
    assert ReportColumns.objects.get(report="inventory_summary").columns == {"sku": "Item", "quantity": "Stock"}
    check = ParallelCheck.objects.get()
    inv = next(c for c in check.result["reports"] if c["name"] == "Inventory quantities")
    assert inv["provided"]


def test_unreadable_amount_names_the_file(admin, today, books):
    r = post(admin, zip_bytes=backup_zip(), reports={"trial_balance": b"Account,Debit,Credit\nCash,lots,\n"})
    assert "Couldn&#x27;t read trial_balance.csv: &#x27;lots&#x27; isn&#x27;t an amount." in r.content.decode()


def test_uploaded_files_are_not_kept(admin, today, books, tmp_path, monkeypatch):
    monkeypatch.setattr(parallel_views, "UPLOAD_ROOT", tmp_path)
    post(admin, zip_bytes=backup_zip(), reports=REPORTS_OK)
    assert ParallelCheck.objects.exists()
    assert list(Path(tmp_path).iterdir()) == []


def test_list_newest_first_and_pdf(admin, admin_user, today, books):
    post(admin, month="2026-10", zip_bytes=backup_zip())
    post(admin, month="2026-11", zip_bytes=backup_zip())
    html = admin.get(URL_LIST).content.decode()
    assert html.index("November 2026") < html.index("October 2026")
    check = ParallelCheck.objects.first()
    r = admin.get(reverse("books:parallel-detail", args=[check.pk]) + "?format=pdf")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"


def test_sidebar_links_for_admins_only(admin, standard_user, today):
    assert 'href="/books/parallel/"' in admin.get("/").content.decode()
    c = Client()
    c.force_login(standard_user)
    assert 'href="/books/parallel/"' not in c.get("/").content.decode()
