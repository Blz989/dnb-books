"""Secure cookies and HSTS on HTTPS, password reset pages removed (Task 2 of the sign-in hardening plan)."""
from django.test import Client

LOGIN = "/accounts/login/"
HTTPS = {"HTTP_X_FORWARDED_PROTO": "https"}


def sign_in(client, **headers):
    client.get(LOGIN, **headers)  # sets the CSRF cookie
    return client.post(LOGIN, {"username": "standard", "password": "pw"}, **headers)


def test_https_cookies_are_secure_and_hsts_is_sent(standard_user):
    c = Client()
    page = c.get(LOGIN, **HTTPS)
    assert page["Strict-Transport-Security"] == "max-age=31536000"
    assert page.cookies["csrftoken"]["secure"] is True
    r = c.post(LOGIN, {"username": "standard", "password": "pw"}, **HTTPS)
    assert r.status_code == 302
    assert r.cookies["sessionid"]["secure"] is True
    assert "includeSubDomains" not in r.get("Strict-Transport-Security", "")


def test_http_on_the_office_network_still_signs_in(standard_user):
    c = Client()
    page = c.get(LOGIN)
    assert "Strict-Transport-Security" not in page
    assert not page.cookies["csrftoken"]["secure"]
    r = sign_in(c)
    assert r.status_code == 302
    assert not r.cookies["sessionid"]["secure"]
    assert c.get("/").status_code == 200


def test_no_https_redirect(db):
    assert Client().get(LOGIN).status_code == 200


def test_password_reset_pages_are_gone(db):
    c = Client()
    for url in ("/accounts/password_reset/", "/accounts/password_reset/done/", "/accounts/reset/x/y/",
                "/accounts/reset/done/"):
        assert c.get(url).status_code == 404, url


def test_sign_in_page_says_ask_an_admin(db):
    assert "Forgot your password? Ask an admin to reset it." in Client().get(LOGIN).content.decode()


def test_signed_in_users_can_still_change_their_password(standard_user):
    c = Client()
    c.force_login(standard_user)
    assert c.get("/accounts/password_change/").status_code == 200
