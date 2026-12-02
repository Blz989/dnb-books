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
    assert one("NOPE") == ["Line 1: no item has SKU NOPE."]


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
