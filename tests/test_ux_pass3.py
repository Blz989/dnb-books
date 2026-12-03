"""UX audit pass 3 (spec docs/superpowers/specs/2026-12-03-ux-audit-3-design.md)."""
import pytest


@pytest.fixture
def adm(client, admin_user):
    client.force_login(admin_user)
    return client


# ---- 1. line tables become cards on a phone ----

LINE_FORMS = [
    "/sales/invoices/new/", "/sales/orders/new/", "/sales/credits/new/",
    "/purchasing/bills/new/", "/purchasing/orders/new/", "/purchasing/credits/new/",
    "/items/adjust/", "/books/journal/new/", "/books/recurring/new/", "/purchasing/recurring/new/",
]


@pytest.mark.parametrize("path", LINE_FORMS)
def test_line_entry_tables_are_marked_for_phone_cards(adm, sales_settings, purchasing_settings, inv_settings, path):
    html = adm.get(path).content.decode()
    assert 'class="data line-entry"' in html, path


def test_phone_card_css_and_labels():
    from pathlib import Path

    css = Path("core/static/core/app.css").read_text()
    assert "table.line-entry thead { display: none; }" in css
    js = Path("core/static/core/labels.js").read_text()
    assert "line-entry" in js and "dataset.l" in js


# ---- 2. the final destructive button is red ----

DESTRUCTIVE_TEMPLATES = [
    "sales/templates/sales/void_form.html", "sales/templates/sales/invoice_void.html",
    "sales/templates/sales/invoice_write_off.html", "purchasing/templates/purchasing/void_form.html",
    "purchasing/templates/purchasing/bill_void.html", "banking/templates/banking/transfer_void.html",
    "items/templates/items/void_movement.html",
]


@pytest.mark.parametrize("path", DESTRUCTIVE_TEMPLATES)
def test_final_void_button_is_red(path):
    import re
    from pathlib import Path

    html = Path(path).read_text()
    buttons = re.findall(r'<button type="submit"[^>]*>(?:Void|Write off)[^<]*</button>', html)
    assert buttons and all('class="btn danger"' in b for b in buttons), path


@pytest.mark.parametrize("path", ["items/templates/items/item_detail.html", "items/templates/items/adjustment_list.html"])
def test_stock_history_void_link_is_red(path):
    from pathlib import Path

    assert '<a class="danger-link" href="{% url \'items:void-movement\' m.pk %}">Void</a>' in Path(path).read_text()


def test_danger_link_style_exists():
    from pathlib import Path

    assert "a.danger-link" in Path("core/static/core/app.css").read_text()


# ---- 3, 4, 5. sales order money, true statuses, one header and button order ----

from datetime import date as _date
from decimal import Decimal as D


@pytest.fixture
def paid_order(inv_settings, purchasing_settings, sales_settings, make_item, customer, admin_user, cash):
    from contacts.models import Vendor
    from purchasing.posting.orders import create_drop_ship_pos
    from sales.models import Fulfillment, PaymentMethod
    from sales.posting.invoices import invoice_from_order
    from sales.posting.orders import OrderLineSpec, create_order
    from sales.posting.receipts import receive_payment

    Vendor.objects.create(name="Acme Mfg")
    gadget = make_item("GADGET", sale_price="9.5000", purchase_cost="4.0000")
    order = create_order(customer=customer, date=_date(2026, 10, 1), user=admin_user, lines=[
        OrderLineSpec(gadget, 3, D("9.50"), fulfillment=Fulfillment.DROP_SHIP, drop_ship_vendor="Acme Mfg")])
    (po,) = create_drop_ship_pos(order, user=admin_user, date=_date(2026, 10, 2))
    line = order.lines.get()
    invoice = invoice_from_order(order, date=_date(2026, 10, 5), quantities={line.pk: 2}, user=admin_user)
    receive_payment(customer=customer, date=_date(2026, 10, 6), method=PaymentMethod.ACH, amount=D("19.00"),
                    user=admin_user, bank_account=cash, applications=[(invoice, D("19.00"))])
    return order, po, invoice


def test_sales_order_page_shows_amounts_and_total(adm, paid_order):
    order, _, _ = paid_order
    html = adm.get(f"/sales/orders/{order.number}/").content.decode()
    assert '<th class="num">Amount</th>' in html and "28.50" in html


def test_sales_order_list_shows_total_by_default():
    from sales.lists import ORDERS

    total = next(c for c in ORDERS.columns if c.key == "total")
    assert total.default


def test_order_page_shows_paid_invoice_as_paid(adm, paid_order):
    order, _, invoice = paid_order
    html = adm.get(f"/sales/orders/{order.number}/").content.decode()
    row = html[html.index(invoice.number, html.index("<h2>Invoices</h2>")):]
    row = row[:row.index("</tr>")]
    assert '<span class="tag ns">Paid</span>' in row and ">Open<" not in row


def test_doc_status_rules():
    from core.doc_status import doc_status

    today = _date(2026, 12, 3)
    assert doc_status("VOID", D("5"), today, today) == "Void"
    assert doc_status("OPEN", D("0"), _date(2026, 1, 1), today) == "Paid"
    assert doc_status("OPEN", D("5"), _date(2026, 12, 2), today) == "Overdue"
    assert doc_status("OPEN", D("5"), today, today) == "Open"


def test_invoice_header_has_status_and_button_order(adm, paid_order, customer, admin_user):
    from contacts.models import Terms
    from sales.models import Fulfillment
    from sales.posting.invoices import InvoiceLineSpec, create_invoice
    from items.models import Item

    gadget = Item.objects.get(sku="GADGET")
    inv = create_invoice(customer=customer, date=_date(2026, 12, 1), user=admin_user, terms=Terms.NET_30,
                         lines=[InvoiceLineSpec(gadget, 1, D("9.50"), fulfillment=Fulfillment.DROP_SHIP, drop_ship_vendor="Acme Mfg")])
    html = adm.get(f"/sales/invoices/{inv.number}/").content.decode()
    top = html[html.index('<div class="sub">'):html.index('<div class="kpis">')]
    assert '<span class="tag">Open</span>' in top
    order = [top.index(s) for s in (">Edit<", ">Download PDF<", "<details class=\"more", ">Receive payment<", ">Void<")]
    assert order == sorted(order)
    more = top[top.index('<details class="more'):top.index("</details>")]
    assert "Packing slip" in more and "Write off" in more


def test_bill_header_has_status(adm, paid_order, admin_user):
    from purchasing.posting.bills import bill_from_po

    _, po, _ = paid_order
    bill = bill_from_po(po, date=_date(2026, 10, 7), vendor_invoice_number="A-1", quantities={l.pk: 3 for l in po.lines.all()}, user=admin_user)
    html = adm.get(f"/purchasing/bills/{bill.number}/").content.decode()
    top = html[html.index('<div class="sub">'):html.index('<div class="kpis">')]
    assert '<span class="tag overdue">Overdue</span>' in top or '<span class="tag">Open</span>' in top
    order = [top.index(s) for s in (">Edit<", ">Pay<", ">Void<")]
    assert order == sorted(order)


# ---- 6. line columns in the saved page's order ----

@pytest.mark.parametrize("path", ["/sales/invoices/new/", "/sales/orders/new/", "/purchasing/bills/new/", "/purchasing/orders/new/"])
def test_line_columns_follow_saved_page_order(adm, sales_settings, purchasing_settings, inv_settings, path):
    html = adm.get(path).content.decode()
    head = html[html.index('id="doc-lines"'):]
    head = head[:head.index("</thead>")]
    order = [head.index(s) for s in ("Item (name or SKU)", ">Description<", ">Qty<", ">Price<", ">Amount<")]
    assert order == sorted(order), path


def test_sales_line_price_placeholder_and_vendor_toggle(adm, sales_settings, inv_settings):
    from pathlib import Path

    html = adm.get("/sales/invoices/new/").content.decode()
    assert 'placeholder="Price"' in html and 'class="ds-vendor"' in html
    assert "ds-off" in Path("core/static/core/item_pick.js").read_text()
    assert "tr.ds-off td.ds-vendor input { visibility: hidden; }" in Path("core/static/core/app.css").read_text()


# ---- 7. vendor payments in the sidebar ----

def test_vendor_payments_link_and_highlight(adm, purchasing_settings):
    html = adm.get("/purchasing/payments/").content.decode()
    assert '<a href="/purchasing/payments/" class="on">Vendor payments</a>' in html
    assert '<a href="/purchasing/pay/">Pay bills</a>' in html
    assert 'class="on">Vendor payments</a>' in adm.get("/purchasing/payments/new/").content.decode()


# ---- 8. screen dates ----

def test_handling_screen_label_keeps_bill_label():
    from handling.periods import Period

    p = Period(_date(2026, 9, 1), _date(2026, 9, 15))
    assert p.screen_label == "2026-09-01 to 2026-09-15"
    assert p.label == "Sep 1–15, 2026"


def test_journal_posted_and_connection_times_use_screen_format():
    from pathlib import Path

    assert 'posted_at|date:"Y-m-d H:i"' in Path("ledger/templates/books/journal_detail.html").read_text()
    assert 'c.at|date:"Y-m-d H:i"' in Path("mcpserver/templates/mcpserver/connections.html").read_text()


def test_audit_log_shows_changed_dates_as_iso(adm, customer, admin_user, sales_settings, inv_settings, make_item):
    from sales.models import Terms
    from sales.posting.invoices import InvoiceLineSpec, create_invoice

    from items.models import ItemType

    item = make_item("THING", item_type=ItemType.NON_STOCK, costing_method="", cogs_account=None, inventory_account=None)
    inv = create_invoice(customer=customer, date=_date(2026, 11, 2), user=admin_user, terms=Terms.NET_30,
                         lines=[InvoiceLineSpec(item, 1, D("5.00"))])
    inv.notes = "x"
    inv.due_date = _date(2026, 12, 3)
    inv.save()
    html = adm.get("/settings/audit-log/").content.decode()
    assert "2026-12-03" in html and "Dec. 3, 2026" not in html


# ---- 9. one name per create button ----

@pytest.mark.parametrize("path,label", [
    ("/books/journal/", "+ New journal entry"), ("/purchasing/recurring/", "+ New recurring bill"),
    ("/books/recurring/", "+ New recurring journal entry"), ("/books/accounts/", "+ New account"),
    ("/settings/users/", "+ New user"), ("/settings/payment-terms/", "+ New payment term"),
    ("/banking/", "+ New bank account"), ("/items/counts/", "+ New count"), ("/banking/inbox/", "+ New transfer"),
])
def test_create_buttons_read_plus_new(adm, sales_settings, purchasing_settings, inv_settings, path, label):
    assert f">{label}</a>" in adm.get(path).content.decode(), path


def test_titles_add_line_and_save_labels():
    from pathlib import Path

    assert "New bank account" in Path("banking/templates/banking/account_form.html").read_text()
    assert "{% block page_title %}New count{% endblock %}" in Path("items/templates/items/count_start.html").read_text()
    for p in ["ledger/templates/books/journal_form.html", "ledger/templates/books/recurring_form.html",
              "purchasing/templates/purchasing/_expense_rows.html"]:
        assert ">+ Add line<" in Path(p).read_text() and ">Add line<" not in Path(p).read_text().replace(">+ Add line<", ""), p
    assert ">Save user<" in Path("core/templates/core/settings/user_form.html").read_text()
    assert ">Save payment term<" in Path("core/templates/core/settings/payment_term_form.html").read_text()
    assert ">Save sales order<" in Path("sales/templates/sales/order_form.html").read_text()


# ---- 10. Download CSV beside Download PDF ----

def test_report_csv_link_beside_pdf(adm, sales_settings):
    html = adm.get("/reports/open-sales-orders/").content.decode()
    assert 'href="/reports/open-sales-orders/?format=csv"' in html
    assert html.index("Download PDF") < html.index("Download CSV") < html.index('class="split reports')
    assert 'name="format" value="csv"' not in html


def test_csv_link_carries_the_report_query(adm):
    html = adm.get("/reports/profit-and-loss/?start=2026-01-01&end=2026-06-30").content.decode()
    assert 'href="/reports/profit-and-loss/?start=2026-01-01&amp;end=2026-06-30&amp;format=csv"' in html


def test_no_csv_link_where_there_is_no_export(adm):
    assert "Download CSV" not in adm.get("/reports/cash-forecast/").content.decode()


def test_1099_csv_only_for_admins(client, admin_user, django_user_model, purchasing_settings):
    client.force_login(admin_user)
    assert "Download CSV" in client.get("/reports/1099-summary/").content.decode()
    clerk = django_user_model.objects.create_user("clerk", password="x-pass-123")
    client.force_login(clerk)
    assert "Download CSV" not in client.get("/reports/1099-summary/").content.decode()


# ---- 11. single payment loads at once ----

def test_single_payment_vendor_autosubmits(adm, purchasing_settings):
    html = adm.get("/purchasing/payments/new/").content.decode()
    assert '<form method="get" data-autosubmit>' in html and ">Continue<" in html


# ---- 12. status filters match the tags ----

@pytest.fixture
def four_invoices(customer, admin_user, sales_settings, inv_settings, make_item, cash):
    from django.utils import timezone

    from sales.models import PaymentMethod
    from sales.posting.invoices import InvoiceLineSpec, create_invoice, void_invoice
    from sales.posting.receipts import receive_payment

    from items.models import ItemType

    item = make_item("THING", item_type=ItemType.NON_STOCK, costing_method="", cogs_account=None, inventory_account=None)
    today = timezone.localdate()

    def inv(day):
        return create_invoice(customer=customer, date=day, user=admin_user, lines=[InvoiceLineSpec(item, 1, D("5.00"))])

    late, fresh, paid, voided = inv(_date(2026, 1, 5)), inv(today), inv(_date(2026, 1, 6)), inv(today)
    receive_payment(customer=customer, date=_date(2026, 1, 7), method=PaymentMethod.ACH, amount=D("5.00"),
                    user=admin_user, bank_account=cash, applications=[(paid, D("5.00"))])
    void_invoice(voided, user=admin_user, reason="mistake")
    return {"late": late, "fresh": fresh, "paid": paid, "voided": voided}


def _listed(adm, **params):
    return {r["invoice"].number for r in adm.get("/sales/invoices/", params).context["rows"]}


def test_invoice_status_filter(adm, four_invoices):
    n = {k: v.number for k, v in four_invoices.items()}
    assert _listed(adm, status="open") == {n["late"], n["fresh"]}
    assert _listed(adm, status="overdue") == {n["late"]}
    assert _listed(adm, status="paid") == {n["paid"]}
    assert _listed(adm, status="void") == {n["voided"]}
    assert _listed(adm) == set(n.values())


def test_old_invoice_filter_links_still_work(adm, four_invoices):
    n = {k: v.number for k, v in four_invoices.items()}
    assert _listed(adm, overdue="1") == {n["late"]}
    assert _listed(adm, unpaid="1") == {n["late"], n["fresh"]}
    assert _listed(adm, status="VOID") == {n["voided"]}


def test_invoice_list_tags_and_filter_markup(adm, four_invoices):
    html = adm.get("/sales/invoices/").content.decode()
    for tag in ('<span class="tag">Open</span>', '<span class="tag overdue">Overdue</span>',
                '<span class="tag ns">Paid</span>', '<span class="tag void">Void</span>'):
        assert tag in html
    assert "Unpaid only" not in html and "Overdue only" not in html
    assert '<option value="overdue">Overdue</option>' in html


def test_bill_status_filter_and_old_link(adm, paid_order, admin_user):
    from purchasing.posting.bills import bill_from_po

    _, po, _ = paid_order
    bill = bill_from_po(po, date=_date(2026, 10, 7), vendor_invoice_number="A-1",
                        quantities={l.pk: 3 for l in po.lines.all()}, user=admin_user)
    rows = lambda **p: {r["bill"].number for r in adm.get("/purchasing/bills/", p).context["rows"]}
    assert rows(status="overdue") == {bill.number} == rows(overdue="1")
    assert rows(status="paid") == set()
    html = adm.get("/purchasing/bills/").content.decode()
    assert "Overdue only" not in html and '<span class="tag overdue">Overdue</span>' in html


# ---- 13. wording ----

def test_wording_list():
    from pathlib import Path

    read = lambda p: Path(p).read_text()
    assert "No files yet. Add a PDF, a receipt, or any proof that goes with this record." in read("core/templates/core/_attachments.html")
    assert '"Canceled. Nothing was changed in the books."' in read("banking/views/reconcile.py")
    detail = read("items/templates/items/item_detail.html")
    assert ">Adjust quantity</a>" in detail and ">Adjust value</a>" in detail
    assert read("contacts/templates/contacts/customer_detail.html").count("Unapplied payments and credits") == 2
    assert "Not reconciled in 40 days or never" in read("core/templates/core/home.html")
    assert "(never reconciled)" in read("core/templates/core/home.html")
    assert "{% block page_title %}Statement for {{ customer.name }}{% endblock %}" in read("sales/templates/sales/statement.html")
    assert 'Column("type", "Kind", "item_type")' in read("items/lists.py")
    assert "<th>Kind</th>" in read("banking/templates/banking/_register_table.html")

