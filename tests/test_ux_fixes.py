"""UX audit fixes (spec docs/superpowers/specs/2026-12-02-ux-audit-fixes-design.md)."""
import pytest


@pytest.fixture
def adm(client, admin_user):
    client.force_login(admin_user)
    return client


# ---- 1. sidebar ----

def test_sidebar_opens_only_the_current_group(adm, db):
    html = adm.get("/sales/invoices/").content.decode()
    # Every group is open in the HTML (no-JavaScript fallback); the script closes all but the current one.
    assert html.count('<details class="grp"') == 5 and html.count('" open>') >= 5
    assert 'd.open = !!d.querySelector("a.on") || opened.indexOf(d.dataset.grp) !== -1' in html
    assert '"dnb-nav-open"' in html and "dnb-nav-collapsed" not in html


# ---- 6. dropdown placeholders ----

@pytest.mark.parametrize("name,label", [
    ("customer", "Choose a customer"), ("vendor", "Choose a vendor"), ("paid_from", "Choose an account"),
    ("default_expense_account", "Choose an account"), ("exp-0-account", "Choose an account"),
    ("category", "No category"), ("kind", "Choose one"),
])
def test_blank_choice_labels(name, label):
    from core.templatetags.forms_extra import blank_choice

    assert blank_choice(name) == label


def test_no_dashes_left_on_entry_forms(adm, sales_settings, purchasing_settings, inv_settings):
    for path in ("/sales/invoices/new/", "/purchasing/bills/new/", "/vendors/new/", "/items/new/", "/books/accounts/new/"):
        html = adm.get(path).content.decode()
        assert ">---------<" not in html, path
    assert '<option value="" selected>Choose a customer</option>' in adm.get("/sales/invoices/new/").content.decode()


# ---- 2 and 7. one item picker, totals ----

@pytest.fixture
def widget(make_item, sales_settings):
    from decimal import Decimal

    item = make_item("WID-1", name="Blue Widget")
    item.sale_price = Decimal("12.50")
    item.save()
    return item


@pytest.mark.parametrize("typed", ["WID-1", "wid-1", "Blue Widget", "Blue Widget (WID-1)"])
def test_sales_lines_accept_sku_name_or_label(widget, typed):
    from sales.views.common import parse_rows

    rows = [{"index": 0, "sku": typed, "quantity": "2", "price": "", "description": "", "fulfillment": "STOCK",
             "vendor": "", "ref": ""}]
    parsed, errors = parse_rows(rows)
    assert errors == [] and parsed[0]["item"] == widget and str(parsed[0]["price"]) == "12.5000"


def test_sales_line_messages(widget, make_item):
    from sales.views.common import parse_rows

    make_item("WID-2", name="Blue Widget")

    def one(sku):
        return parse_rows([{"index": 0, "sku": sku, "quantity": "1", "price": "", "description": "",
                            "fulfillment": "STOCK", "vendor": "", "ref": ""}])[1]
    assert one("Blue Widget") == ["Line 1: more than one item is named Blue Widget. Pick one from the list."]
    assert one("NOPE") == ["Line 1: no item matches NOPE. Pick one from the list."]


def test_search_returns_sale_price(adm, widget):
    rows = adm.get("/items/search/", {"q": "blue"}).json()["results"]
    assert rows[0]["price"] == "12.50" and rows[0]["label"] == "Blue Widget (WID-1)"


def test_four_forms_have_picker_amounts_and_totals(adm, sales_settings, purchasing_settings, inv_settings):
    for path, price in [("/sales/invoices/new/", "sale"), ("/sales/orders/new/", "sale"),
                        ("/purchasing/bills/new/", "cost"), ("/purchasing/orders/new/", "cost")]:
        html = adm.get(path).content.decode()
        assert f'data-price="{price}" data-total' in html and 'class="item-pick"' in html, path
        assert "data-amount" in html and "data-doc-total" in html and "core/doc_total.js" in html, path
        assert 'list="sku-list"' not in html, path


# ---- 3. bank inbox ----

def test_inbox_row_has_one_main_action_and_a_more_menu(adm, db):
    from django.core.management import call_command

    call_command("seed_demo", verbosity=0)
    html = adm.get("/banking/inbox/").content.decode()
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    rows = [r for r in body.split("</tr>") if "<td" in r]
    assert rows
    for r in rows:
        assert r.count('class="btn primary"') == 1  # Confirm, or Choose when there is no suggestion
        assert '<details class="more"><summary class="btn">More</summary>' in r
    assert "% match</span>" in body
    assert html.index("Confirm ticked rows") < html.index("<tbody>")  # also above the table
    assert "data-tick-all" in html


# ---- 4 and 15. document pages ----

@pytest.fixture
def seeded(adm, db):
    from django.core.management import call_command

    call_command("seed_demo", verbosity=0)
    return adm


def _actions(html):
    return html.split('class="page-actions"')[1].split("</div>")[0] if 'class="page-actions"' in html else html


def test_paid_invoice_hides_payment_actions_and_void_is_red(seeded):
    from sales.balances import invoice_balance
    from sales.models import Invoice

    paid = next(i for i in Invoice.objects.filter(status="OPEN") if invoice_balance(i) == 0)
    html = seeded.get(f"/sales/invoices/{paid.number}/").content.decode()
    assert "Receive payment</a>" not in html and ">Write off<" not in html
    assert f'class="btn danger" href="/sales/invoices/{paid.number}/void/"' in html


def test_open_invoice_makes_receive_payment_primary(seeded):
    from sales.balances import invoice_balance
    from sales.models import Invoice

    due = next(i for i in Invoice.objects.filter(status="OPEN") if invoice_balance(i) > 0)
    html = seeded.get(f"/sales/invoices/{due.number}/").content.decode()
    assert '<a class="btn primary" href="/sales/payments/new/?customer=' in html


@pytest.mark.parametrize("path", ["/sales/payments/PMT-00001/", "/sales/credits/CN-00001/", "/sales/deposits/DEP-00001/",
                                  "/purchasing/bills/BILL-00001/", "/purchasing/payments/VP-00001/",
                                  "/purchasing/credits/VC-00001/"])
def test_void_is_red_everywhere(seeded, path):
    html = seeded.get(path).content.decode()
    assert 'class="btn danger"' in html and ">Void</a>" in html
    assert '<a class="btn" href="' + path + 'void/"' not in html


def test_empty_sections_are_one_line(seeded):
    from sales.models import Invoice

    inv = Invoice.objects.filter(revision=1, status="OPEN").first()
    html = seeded.get(f"/sales/invoices/{inv.number}/").content.decode()
    assert "<p class=\"empty-line\">This invoice hasn't been edited.</p>" in html
    assert "<th>Saved over on</th>" not in html


# ---- 5. reports page ----

def test_reports_page_lists_every_report(adm, db):
    from core.report_catalog import catalog

    html = adm.get("/reports/").content.decode()
    assert 'class="subnav report-nav"' not in html and "data-report-search" in html and "data-report-split" not in html
    for g in catalog():
        for r in g["reports"]:
            assert f'href="{r["url"]}"' in html, r["name"]


# ---- 8 to 14. polish ----

def test_base_loads_line_labels_script(adm, db):
    assert "core/labels.js" in adm.get("/").content.decode()


def test_screen_dates_use_one_format(seeded):
    html = seeded.get("/books/journal/").content.decode()
    body = html.split("<tbody>")[1]
    import re

    assert re.search(r'<td class="nowrap">20\d\d-\d\d-\d\d</td>', body)
    assert not re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}, 20\d\d", body)


def test_home_backup_tile_does_not_repeat_the_banner(adm, db):
    html = adm.get("/").content.decode()
    msg = "No successful backup in the last 26 hours."
    assert html.count(msg) == 1 and "banner warning" in html


def test_pay_bills_one_primary_and_last_paid_from(seeded):
    from purchasing.models import VendorPayment
    from sales.models import DocStatus

    html = seeded.get("/purchasing/pay/").content.decode()
    assert '<button type="submit" class="btn">Show bills</button>' in html
    last = VendorPayment.objects.exclude(status=DocStatus.VOID).order_by("-date", "-id").first()
    import re

    assert re.search(rf'<option value="{last.paid_from_id}" data-subtype="[A-Z_]+" selected>', html)


def test_report_pages_keep_a_collapsible_list(adm, db):
    html = adm.get("/reports/ap-aging/").content.decode()
    assert 'class="subnav report-nav"' in html and html.count('<details class="report-group"') == 6
    assert 'href="/reports/ap-aging/" class="on" aria-current="page"' in html
    assert "data-report-hide" in html and "data-report-show" in html and '"dnb-report-groups-open"' in html
    assert '<div class="split reports" data-report-split>' in html


def test_wide_reports_get_the_list_hidden_by_default(adm, db):
    html = adm.get("/reports/bank-register/").content.decode()
    assert '<div class="split reports wide-default" data-report-split>' in html


def test_report_page_shows_no_template_comment(adm, db):
    assert "The report list sits on the left" not in adm.get("/reports/ap-aging/").content.decode()


# ---- pass 2, 1. unapplied payment asks first ----

def test_payment_left_unapplied_asks_first(seeded):
    from sales.models import Payment
    from contacts.models import Customer

    c = Customer.objects.get(name="Riverside School District")
    before = Payment.objects.count()
    data = {"token": "ask1", "customer": c.pk, "date": "2026-12-01", "method": "CHECK", "amount": "50.00"}
    html = seeded.post("/sales/payments/new/", data).content.decode()
    assert "50.00 isn't applied to any invoice" in html and 'name="leave_credit" value="1"' in html
    assert 'name="fill" value="oldest" class="btn primary"' in html and Payment.objects.count() == before
    r = seeded.post("/sales/payments/new/", {**data, "leave_credit": "1"})
    assert r.status_code == 302 and Payment.objects.count() == before + 1


def test_fully_applied_payment_does_not_ask(seeded):
    from sales.balances import invoice_balance
    from sales.models import Invoice, Payment

    inv = next(i for i in Invoice.objects.filter(status="OPEN") if invoice_balance(i) > 0)
    amt = f"{invoice_balance(inv):.2f}"
    r = seeded.post("/sales/payments/new/", {"token": "ask2", "customer": inv.customer_id, "date": "2026-12-01",
                                            "method": "CHECK", "amount": amt, f"apply-{inv.pk}": amt})
    assert r.status_code == 302 and Payment.objects.filter(amount=amt).exists()


# ---- pass 2, 2. settings pages warn about unsaved sections ----

@pytest.mark.parametrize("path,sections", [
    ("/sales/settings/", ["Settings", "Document numbering"]),
    ("/purchasing/settings/", ["Settings", "Numbering", "1099 thresholds"]),
    ("/items/settings/", ["Settings", "SKU series"]),
])
def test_settings_sections_are_named(adm, sales_settings, purchasing_settings, inv_settings, path, sections):
    html = adm.get(path).content.decode()
    for s in sections:
        assert f'data-section="{s}"' in html, s
    assert "core/unsaved.js" in html


# ---- pass 2, 3. month close readiness ----

def test_month_close_shows_readiness(seeded):
    import calendar

    from django.utils import timezone

    html = seeded.get("/books/month-close/").content.decode()
    today = timezone.localdate()
    row = html.split(f"{calendar.month_name[today.month]} {today.year}")[1].split("</tr>")[0]
    assert "In progress" in row and "Close month" not in row
    assert "Not ready" in html and '<ul class="plain">' in html


# ---- pass 2, 5. form errors ----

def test_base_loads_form_errors_script(adm, db):
    assert "core/form_errors.js" in adm.get("/").content.decode()


# ---- pass 2, tables and wording ----

def test_skip_link_and_main_target(adm, db):
    html = adm.get("/").content.decode()
    assert '<a class="skip-link" href="#main">Skip to content</a>' in html and '<main id="main" tabindex="-1">' in html


def test_empty_lists_say_yet(adm, sales_settings, inv_settings):
    assert "No invoices yet." in adm.get("/sales/invoices/").content.decode()
    assert "No invoices match." in adm.get("/sales/invoices/", {"q": "zzz"}).content.decode()
    assert "No items yet." in adm.get("/items/").content.decode()


def test_vendor_balances_empty_message(adm, purchasing_settings):
    assert "Nothing is owed to vendors on this date." in adm.get("/reports/vendor-balances/").content.decode()


def test_labels(adm, db):
    assert "<h1>Payments received</h1>" in adm.get("/sales/payments/").content.decode()
    assert ">Save customer</button>" in adm.get("/customers/new/").content.decode()
    assert ">Save vendor</button>" in adm.get("/vendors/new/").content.decode()


def test_never_reconciled_and_return_to_vendor(seeded):
    from items.models import Item

    assert "Never reconciled" in seeded.get("/banking/reconcile/").content.decode()
    html = seeded.get(f"/items/{Item.objects.get(sku='BOLT-14').sku}/").content.decode()
    assert "Return to vendor" in html


def test_getting_started_on_a_new_install(adm, db):
    html = adm.get("/").content.decode()
    assert "Getting started" in html and "Set up the chart of accounts" in html
    assert html.index("Sales isn't set up yet.") < html.index("Inventory isn't set up yet.")
