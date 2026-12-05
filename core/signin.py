"""Sign-in attempt limits (spec 2026-12-05 sign-in hardening, section 2).

The limit is checked before the password, so a right password doesn't get in while a username or address is
refused. Refused tries are not recorded, so the wait doesn't grow while someone keeps trying."""
from datetime import timedelta

from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone

from .models import SignInFailure

LOCKED = "Too many failed sign-ins. Try again in 15 minutes."
WINDOW = timedelta(minutes=15)
USERNAME_LIMIT = 5
ADDRESS_LIMIT = 30
KEEP = timedelta(days=1)


def _key(username: str) -> str:
    return (username or "").strip().lower()[:150]


def client_address(request) -> str:
    # Through the Cloudflare tunnel every request comes from cloudflared; Cloudflare names the real client.
    return (request.META.get("HTTP_CF_CONNECTING_IP") or request.META.get("REMOTE_ADDR") or "").strip()[:64]


def is_locked(username: str, address: str, now=None) -> bool:
    since = (now or timezone.now()) - WINDOW
    recent = SignInFailure.objects.filter(at__gte=since)
    if recent.filter(username=_key(username)).count() >= USERNAME_LIMIT:
        return True
    return bool(address) and recent.filter(address=address).count() >= ADDRESS_LIMIT


def record_failure(username: str, address: str) -> None:
    SignInFailure.objects.filter(at__lt=timezone.now() - KEEP).delete()
    SignInFailure.objects.create(username=_key(username), address=address)


def clear(username: str) -> None:
    SignInFailure.objects.filter(username=_key(username)).delete()


class _Limited:
    """Mixed into Django's sign-in forms: refuse while locked, record failures, clear on success."""

    locked = False

    def clean(self):
        username = self.data.get("username", "")
        address = client_address(self.request) if self.request is not None else ""
        if is_locked(username, address):
            self.locked = True
            raise forms.ValidationError(LOCKED, code="locked")
        try:
            cleaned = super().clean()
        except forms.ValidationError:
            record_failure(username, address)
            raise
        clear(username)
        return cleaned


class LimitedAuthenticationForm(_Limited, AuthenticationForm):
    pass


class LimitedAdminAuthenticationForm(_Limited, AdminAuthenticationForm):
    pass
