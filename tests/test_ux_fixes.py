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
