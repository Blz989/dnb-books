"""Cutover checklist (Task 6 of the parallel month and cutover plan)."""
from datetime import date, timedelta

import pytest
from django.test import Client
from django.utils import timezone

from backup.models import DrillRun
from ledger.models import AccountingPeriod
from migration import cutover
from migration.models import CutoverStep, ImportRun, ParallelCheck

URL = "/books/cutover/"


def report(name, passed=True, provided=True):
    return {"name": name, "provided": provided, "passed": passed, "failing": 0 if passed else 1, "rows": []}


def result(**failing):
    names = ["Trial balance", "Profit and loss", "A/R aging", "A/P aging", "Inventory quantities", "Inventory values"]
    return {"documents": [], "reports": [report(n, passed=n not in failing.get("names", ())) for n in names]}


def parallel(user, month, status="passed", res=None):
    return ParallelCheck.objects.create(month=month, run_by=user, status=status, result=res or result())


def state(number):
    return next(c for c in cutover.checks() if c.number == number)


@pytest.fixture
def admin(admin_user):
    c = Client()
    c.force_login(admin_user)
    return c


# ---- check 1: the import ----
def test_no_import_on_record(db):
    c = state(1)
    assert (c.state, c.detail) == ("not_yet", "No import on record.")


def test_a_dry_run_does_not_count(db):
    ImportRun.objects.create(started_at=timezone.now(), dry_run=True, succeeded=True, summary={"tieout_passed": True})
    assert state(1).state == "not_yet"


def test_a_clean_import_passes(db):
    ImportRun.objects.create(started_at=timezone.now(), succeeded=True, summary={"tieout_passed": True})
    assert state(1).state == "passed"


def test_an_import_with_accepted_differences_fails(db):
    ImportRun.objects.create(started_at=timezone.now(), succeeded=True,
                             summary={"tieout_passed": False, "accepted_differences": True})
    c = state(1)
    assert (c.state, c.detail) == ("failed", "Imported with differences accepted.")


# ---- check 2: balances and stock ----
def test_balances_pass_on_the_latest_check(admin_user):
    parallel(admin_user, date(2026, 11, 1), status="differences", res=result(names=["Trial balance"]))
    assert state(2).state == "passed"  # trial balance isn't part of check 2


def test_balances_fail_when_ar_differs(admin_user):
    parallel(admin_user, date(2026, 11, 1), status="differences", res=result(names=["A/R aging"]))
    c = state(2)
    assert (c.state, c.detail) == ("failed", "A/R aging differs in the November 2026 check.")


def test_balances_not_yet_without_a_check(db):
    assert state(2).state == "not_yet"


# ---- check 3: a closed month that matches ----
def test_month_close_needs_a_closed_month(admin_user):
    parallel(admin_user, date(2026, 11, 1))
    c = state(3)
    assert (c.state, c.detail) == ("not_yet", "November 2026 passed, but it isn't closed yet in Month close.")
    AccountingPeriod.objects.create(year=2026, month=11, is_closed=True)
    assert state(3).state == "passed"


def test_month_close_not_yet_with_differences(admin_user):
    AccountingPeriod.objects.create(year=2026, month=11, is_closed=True)
    parallel(admin_user, date(2026, 11, 1), status="differences")
    assert state(3).state == "not_yet"


# ---- check 4: restore drill ----
def test_drill_states(db):
    assert (state(4).state, state(4).detail) == ("not_yet", "No restore drill on record.")
    old = DrillRun.objects.create(passed=True, backup_file="a", message="ok")
    DrillRun.objects.filter(pk=old.pk).update(ran_at=timezone.now() - timedelta(days=40))
    assert state(4).state == "not_yet"
    DrillRun.objects.create(passed=False, backup_file="b", message="Restore drill failed: nope")
    assert (state(4).state, state(4).detail) == ("failed", "Restore drill failed: nope")
    DrillRun.objects.create(passed=True, backup_file="c", message="Restore drill passed: c")
    assert state(4).state == "passed"


# ---- steps and banner ----
def test_steps_in_order(db):
    rows = cutover.steps()
    assert len(rows) == 11
    assert rows[-1].label == "Zoho canceled."
    assert not any(r.done for r in rows)


def test_banner(admin_user):
    assert cutover.banner() == "Not ready: 4 checks and 10 steps to go."
    ImportRun.objects.create(started_at=timezone.now(), succeeded=True, summary={"tieout_passed": True})
    AccountingPeriod.objects.create(year=2026, month=11, is_closed=True)
    parallel(admin_user, date(2026, 11, 1))
    DrillRun.objects.create(passed=True, backup_file="c", message="ok")
    for key, _ in cutover.STEPS[:9]:
        CutoverStep.objects.create(key=key, done=True, done_by=admin_user, done_at=timezone.now())
    assert cutover.banner() == "Not ready: 0 checks and 1 step to go."
    CutoverStep.objects.create(key=cutover.STEPS[9][0], done=True, done_by=admin_user, done_at=timezone.now())
    assert cutover.banner() == "Ready to cancel Zoho."


# ---- the page ----
def test_admin_only(standard_user):
    c = Client()
    c.force_login(standard_user)
    assert c.get(URL).status_code == 403


def test_page_shows_checks_steps_and_banner(admin):
    html = admin.get(URL).content.decode()
    assert "Not ready: 4 checks and 10 steps to go." in html
    assert "Imported history matches Zoho" in html and "Zoho canceled." in html


def test_tick_saves_who_and_when(admin, admin_user):
    key = cutover.STEPS[1][0]
    r = admin.post(URL, {"tick": key, "note": "Entered through Dec 4"})
    assert r.status_code == 302
    step = CutoverStep.objects.get(key=key)
    assert step.done and step.done_by == admin_user and step.done_at and step.note == "Entered through Dec 4"
    assert "Entered through Dec 4" in admin.get(URL).content.decode()


def test_untick_needs_a_reason(admin, admin_user):
    key = cutover.STEPS[0][0]
    admin.post(URL, {"tick": key})
    page = admin.get(f"{URL}{key}/untick/")
    assert page.status_code == 200
    r = admin.post(f"{URL}{key}/untick/", {"reason": ""})
    assert "Enter a reason." in r.content.decode()
    assert CutoverStep.objects.get(key=key).done
    r = admin.post(f"{URL}{key}/untick/", {"reason": "Import redone"})
    assert r.status_code == 302
    step = CutoverStep.objects.get(key=key)
    assert not step.done and step.untick_reason == "Import redone"


def test_unknown_step_is_404(admin):
    assert admin.post(URL, {"tick": "nope"}).status_code == 404
    assert admin.get(f"{URL}nope/untick/").status_code == 404


def test_sidebar_link(admin):
    assert 'href="/books/cutover/"' in admin.get("/").content.decode()
