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
