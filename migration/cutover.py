"""Cutover checklist: the four README checks worked out from the books, and the steps done by hand."""
import calendar
from dataclasses import dataclass
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

DRILL_MAX_AGE = timedelta(days=35)
BALANCE_CHECKS = ("A/R aging", "A/P aging", "Inventory quantities", "Inventory values")

# The README's catch-up after the import, then the parallel month and the cancellation. The last step is not
# needed for "Ready to cancel Zoho."
STEPS = [
    ("import", "Back up, dry-run the import, read the tie-out, import."),
    ("bills", "Enter the purchase bills missing since the export."),
    ("sales", "Enter the sales missing since the export."),
    ("opening_recs", "Finish the opening bank and card reconciliations."),
    ("bank_feeds", "Link the banks with Plaid or import statement files."),
    ("inbox", "Work the bank inbox up to date."),
    ("reconcile", "Reconcile each month since the export."),
    ("handling", "Set up handling and bill the listed unbilled orders."),
    ("count", "Count stock and enter the count."),
    ("parallel", "Run the parallel month and close it in both systems."),
    ("zoho_canceled", "Zoho canceled."),
]
STEP_KEYS = {key for key, _ in STEPS}


@dataclass
class CheckStatus:
    number: int
    label: str
    state: str  # "passed" | "not_yet" | "failed"
    detail: str
    when: object = None
    url: str = ""


@dataclass
class StepRow:
    number: int
    key: str
    label: str
    done: bool
    step: object = None  # CutoverStep or None


def _month(d) -> str:
    return f"{calendar.month_name[d.month]} {d.year}"


def _import_check() -> CheckStatus:
    from migration.models import ImportRun

    label = "Imported history matches Zoho"
    run = ImportRun.objects.filter(dry_run=False).order_by("-started_at", "-id").first()
    if run is None:
        return CheckStatus(1, label, "not_yet", "No import on record.")
    url = run.report_pdf.url if run.report_pdf else ""
    if run.succeeded and run.summary.get("tieout_passed"):
        return CheckStatus(1, label, "passed", "The import's tie-out passed.", run.started_at, url)
    if run.succeeded:
        return CheckStatus(1, label, "failed", "Imported with differences accepted.", run.started_at, url)
    return CheckStatus(1, label, "failed", "The latest import didn't finish.", run.started_at, url)


def _balances_check() -> CheckStatus:
    from migration.models import ParallelCheck

    label = "Balances and stock match at cutover"
    check = ParallelCheck.objects.first()
    if check is None:
        return CheckStatus(2, label, "not_yet", "No parallel month check yet.")
    url = reverse("books:parallel-detail", args=[check.pk])
    reports = {r["name"]: r for r in check.result.get("reports", [])}
    for name in BALANCE_CHECKS:
        r = reports.get(name)
        if r is None or not r["provided"]:
            return CheckStatus(2, label, "not_yet", f"{name} wasn't provided in the {_month(check.month)} check.",
                               check.run_at, url)
        if not r["passed"]:
            return CheckStatus(2, label, "failed", f"{name} differs in the {_month(check.month)} check.",
                               check.run_at, url)
    return CheckStatus(2, label, "passed",
                       f"A/R, A/P, and stock match in the {_month(check.month)} check.", check.run_at, url)


def _close_check() -> CheckStatus:
    from ledger.models import AccountingPeriod
    from migration.models import ParallelCheck

    label = "One month-end close matches"
    closed = {(p.year, p.month) for p in AccountingPeriod.objects.filter(is_closed=True)}
    passed = list(ParallelCheck.objects.filter(status=ParallelCheck.Status.PASSED))
    for check in passed:
        if (check.month.year, check.month.month) in closed:
            return CheckStatus(3, label, "passed", f"{_month(check.month)} passed and is closed.", check.run_at,
                               reverse("books:parallel-detail", args=[check.pk]))
    if passed:
        check = passed[0]
        return CheckStatus(3, label, "not_yet",
                           f"{_month(check.month)} passed, but it isn't closed yet in Month close.", check.run_at,
                           reverse("books:periods"))
    return CheckStatus(3, label, "not_yet", "No parallel month check has passed yet.")


def _drill_check() -> CheckStatus:
    from backup.models import DrillRun

    label = "A backup restore drill succeeds"
    drill = DrillRun.objects.first()
    if drill is None:
        return CheckStatus(4, label, "not_yet", "No restore drill on record.")
    if not drill.passed:
        return CheckStatus(4, label, "failed", drill.message, drill.ran_at)
    if timezone.now() - drill.ran_at > DRILL_MAX_AGE:
        return CheckStatus(4, label, "not_yet",
                           f"The last drill passed on {timezone.localtime(drill.ran_at):%Y-%m-%d}, more than 35 days "
                           "ago. The scheduler runs one on the 1st of each month.", drill.ran_at)
    return CheckStatus(4, label, "passed", drill.message, drill.ran_at)


def checks() -> list[CheckStatus]:
    return [_import_check(), _balances_check(), _close_check(), _drill_check()]


def steps() -> list[StepRow]:
    from migration.models import CutoverStep

    saved = {s.key: s for s in CutoverStep.objects.select_related("done_by")}
    return [StepRow(n, key, label, bool(saved.get(key) and saved[key].done), saved.get(key))
            for n, (key, label) in enumerate(STEPS, 1)]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def banner() -> str:
    checks_left = sum(1 for c in checks() if c.state != "passed")
    steps_left = sum(1 for s in steps()[:-1] if not s.done)
    if not checks_left and not steps_left:
        return "Ready to cancel Zoho."
    return f"Not ready: {_plural(checks_left, 'check')} and {_plural(steps_left, 'step')} to go."
