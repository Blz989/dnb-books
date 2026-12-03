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
