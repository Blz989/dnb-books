"""Sign-in attempt limits (Task 1 of the sign-in hardening plan)."""
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from core import signin
from core.models import SignInFailure

LOGIN = "/accounts/login/"
ADMIN_LOGIN = "/admin/login/"
LOCKED = "Too many failed sign-ins. Try again in 15 minutes."
WRONG = "Wrong username or password."


def attempt(client, username, password, url=LOGIN, **headers):
    return client.post(url, {"username": username, "password": password}, **headers)


def fail(client, username, times, **headers):
    for _ in range(times):
        attempt(client, username, "nope", **headers)


def test_message_text():
    assert signin.LOCKED == LOCKED


def test_below_the_limit_shows_the_usual_message(standard_user):
    c = Client()
    r = attempt(c, "standard", "nope")
    assert WRONG in r.content.decode() and LOCKED not in r.content.decode()
    assert SignInFailure.objects.count() == 1


def test_five_failures_lock_the_username_even_with_the_right_password(standard_user):
    c = Client()
    fail(c, "Standard ", 5)  # case and spaces don't make a new username
    r = attempt(c, "standard", "pw")
    assert r.status_code == 200 and LOCKED in r.content.decode()
    assert "_auth_user_id" not in c.session


def test_refused_tries_are_not_recorded(standard_user):
    c = Client()
    fail(c, "standard", 5)
    fail(c, "standard", 3)
    assert SignInFailure.objects.count() == 5


def test_the_lock_lifts_after_15_minutes(standard_user):
    c = Client()
    fail(c, "standard", 5)
    SignInFailure.objects.update(at=timezone.now() - timedelta(minutes=16))
    r = attempt(c, "standard", "pw")
    assert r.status_code == 302


def test_a_success_clears_the_username(standard_user):
    c = Client()
    fail(c, "standard", 4)
    assert attempt(c, "standard", "pw").status_code == 302
    assert not SignInFailure.objects.filter(username="standard").exists()


def test_thirty_failures_from_one_address_lock_it(standard_user):
    c = Client()
    for n in range(30):
        attempt(c, f"guess{n}", "nope")
    r = attempt(c, "standard", "pw")
    assert LOCKED in r.content.decode()
    other = Client(REMOTE_ADDR="10.0.0.9")
    assert attempt(other, "standard", "pw").status_code == 302


def test_cloudflare_address_is_used(standard_user):
    c = Client()
    for n in range(30):
        attempt(c, f"guess{n}", "nope", HTTP_CF_CONNECTING_IP="203.0.113.7")
    assert SignInFailure.objects.filter(address="203.0.113.7").count() == 30
    assert attempt(c, "standard", "pw", HTTP_CF_CONNECTING_IP="203.0.113.8").status_code == 302


def test_old_rows_are_deleted(standard_user):
    old = SignInFailure.objects.create(username="x", address="1.2.3.4")
    SignInFailure.objects.filter(pk=old.pk).update(at=timezone.now() - timedelta(days=2))
    attempt(Client(), "standard", "nope")
    assert not SignInFailure.objects.filter(pk=old.pk).exists()


def test_admin_sign_in_is_limited(admin_user):
    c = Client()
    for _ in range(5):
        attempt(c, "admin", "nope", url=ADMIN_LOGIN)
    r = attempt(c, "admin", "pw", url=ADMIN_LOGIN)
    assert r.status_code == 200 and LOCKED in r.content.decode()


def test_admin_screen_lists_failures(admin_user):
    SignInFailure.objects.create(username="someone", address="1.2.3.4")
    c = Client()
    c.force_login(admin_user)
    r = c.get("/admin/core/signinfailure/")
    assert r.status_code == 200 and "someone" in r.content.decode()


@pytest.mark.parametrize("username,address,expected", [("a", "1", False)])
def test_is_locked_without_rows(db, username, address, expected):
    assert signin.is_locked(username, address) is expected
