"""New customer or vendor from a document form (plan 2026-12-05-new-contact-from-form)."""
import re

import pytest
from auditlog.models import LogEntry
from django.contrib.auth.models import User
from django.test import Client

from contacts.models import Customer, Vendor

CUSTOMER_URL = "/customers/quick-new/"
VENDOR_URL = "/vendors/quick-new/"


@pytest.fixture
def nobody(db):
    return User.objects.create_user("nobody", password="pw")


def signed_in(user, **kwargs):
    c = Client(**kwargs)
    c.force_login(user)
    return c


def field_names(html):
    return re.findall(r'name="([a-z_0-9]+)"', html)


# ---- Task 1: short forms and endpoints ----
def test_customer_fragment_has_the_spec_fields(standard_user):
    r = signed_in(standard_user).get(CUSTOMER_URL)
    body = r.content.decode()
    assert r.status_code == 200 and "<html" not in body
    assert [n for n in field_names(body) if n != "csrfmiddlewaretoken"] == [
        "name", "email", "phone", "billing_address", "terms"]
    assert "New customer" in body and "Add customer" in body and "Cancel" in body
    assert "Billing address" in body and ">Terms<" in body


def test_vendor_fragment_has_the_spec_fields(standard_user):
    body = signed_in(standard_user).get(VENDOR_URL).content.decode()
    assert [n for n in field_names(body) if n != "csrfmiddlewaretoken"] == [
        "name", "email", "phone", "address", "terms", "is_1099"]
    assert "New vendor" in body and "Add vendor" in body and "Gets a 1099" in body


def test_post_creates_the_customer(standard_user):
    r = signed_in(standard_user).post(CUSTOMER_URL, {
        "name": " Lakeside Builders ", "email": "ap@lakeside.example", "phone": "555-0100",
        "billing_address": "12 Shore Rd\nLakeside, MN", "terms": "NET_15"})
    assert r.status_code == 201
    c = Customer.objects.get(name="Lakeside Builders")
    assert r.json() == {"id": c.pk, "name": "Lakeside Builders"}
    assert (c.email, c.phone, c.billing_address, c.terms, c.is_active) == (
        "ap@lakeside.example", "555-0100", "12 Shore Rd\nLakeside, MN", "NET_15", True)
    assert LogEntry.objects.get_for_object(c).exists()


def test_post_creates_the_vendor(standard_user):
    r = signed_in(standard_user).post(VENDOR_URL, {
        "name": "North Pipe Co", "email": "", "phone": "", "address": "4 Mill St", "terms": "NET_30",
        "is_1099": "on"})
    assert r.status_code == 201
    v = Vendor.objects.get(name="North Pipe Co")
    assert r.json() == {"id": v.pk, "name": "North Pipe Co"}
    assert (v.address, v.is_1099, v.is_active) == ("4 Mill St", True, True)


def test_blank_name_shows_the_full_page_message(standard_user):
    r = signed_in(standard_user).post(CUSTOMER_URL, {"name": "", "terms": "NET_30"})
    assert r.status_code == 400
    body = r.content.decode()
    assert "This field is required." in body
    assert 'name="name"' in body and not Customer.objects.exists()


def test_duplicate_names_use_the_full_page_messages(standard_user, customer):
    from contacts.models import duplicate_name_message

    r = signed_in(standard_user).post(CUSTOMER_URL, {"name": customer.name.upper(), "terms": "NET_30"})
    assert r.status_code == 400 and duplicate_name_message(customer.name.upper()) in r.content.decode()
    Vendor.objects.create(name="Acme Mfg")
    r = signed_in(standard_user).post(VENDOR_URL, {"name": "acme mfg", "terms": "NET_30"})
    assert r.status_code == 400 and "A vendor named acme mfg already exists." in r.content.decode()


def test_bad_email_stays_in_the_dialog(standard_user):
    r = signed_in(standard_user).post(CUSTOMER_URL, {"name": "X", "email": "nope", "terms": "NET_30"})
    assert r.status_code == 400 and "Enter a valid email address." in r.content.decode()


@pytest.mark.parametrize("url", [CUSTOMER_URL, VENDOR_URL])
def test_without_the_add_permission_it_is_refused(nobody, url):
    c = signed_in(nobody)
    assert c.get(url).status_code == 403
    assert c.post(url, {"name": "Sneaky", "terms": "NET_30"}).status_code == 403
    assert not Customer.objects.filter(name="Sneaky").exists() and not Vendor.objects.filter(name="Sneaky").exists()


@pytest.mark.parametrize("url", [CUSTOMER_URL, VENDOR_URL])
def test_post_needs_the_csrf_token(standard_user, url):
    r = signed_in(standard_user, enforce_csrf_checks=True).post(url, {"name": "No Token", "terms": "NET_30"})
    assert r.status_code == 403
    assert not Customer.objects.filter(name="No Token").exists()


# ---- Task 2: link and dialog on the six forms ----
CUSTOMER_PAGES = ["/sales/invoices/new/", "/sales/orders/new/", "/sales/credits/new/"]
VENDOR_PAGES = ["/purchasing/bills/new/", "/purchasing/orders/new/", "/purchasing/credits/new/",
                "/purchasing/credits/new/?kind=allowance"]


@pytest.fixture
def books(inv_settings, purchasing_settings, sales_settings):
    return None


def link(body, word, full_url, endpoint):
    m = re.search(r'<a [^>]*data-quick-new="[^"]*"[^>]*>\+ New ' + word + "</a>", body)
    assert m, f"no + New {word} link"
    tag = m.group(0)
    assert f'href="{full_url}"' in tag and 'target="_blank"' in tag
    assert f'data-quick-new="{endpoint}"' in tag
    return tag


@pytest.mark.parametrize("url", CUSTOMER_PAGES)
def test_customer_pages_have_the_link(books, standard_user, url):
    body = signed_in(standard_user).get(url).content.decode()
    tag = link(body, "customer", "/customers/new/", CUSTOMER_URL)
    assert 'data-quick-target="id_customer"' in tag
    assert "core/quick_contact.js" in body


@pytest.mark.parametrize("url", VENDOR_PAGES)
def test_vendor_pages_have_the_link(books, standard_user, url):
    body = signed_in(standard_user).get(url).content.decode()
    tag = link(body, "vendor", "/vendors/new/", VENDOR_URL)
    assert 'data-quick-target="id_vendor"' in tag
    assert "core/quick_contact.js" in body


def test_no_link_without_the_add_permission(books, nobody):
    c = signed_in(nobody)
    for url in ("/sales/invoices/new/", "/purchasing/bills/new/"):
        r = c.get(url)
        assert r.status_code == 200
        body = r.content.decode()
        assert "+ New customer" not in body and "+ New vendor" not in body and "quick_contact.js" not in body


def test_other_customer_boxes_have_no_link(books, standard_user):
    body = signed_in(standard_user).get("/sales/payments/new/").content.decode()
    assert "+ New customer" not in body
