"""Parallel month check and cutover checklist screens (Accountant group, admin only)."""
import calendar
import secrets
import shutil
import tempfile
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path

from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from core.report_pdf import pdf_export
from core.roles import require_admin
from migration import parallel
from migration.models import ParallelCheck, ReportColumns
from migration.zoho.reader import ExportError, read_export
from migration.zoho_reports import REPORTS, ROLE_LABELS, MissingColumns, ReportError, read_report

# Uploads wait here between a column question and the run that follows it, then are deleted. Kept out of the
# media folder so they never reach a backup.
UPLOAD_ROOT = Path(tempfile.gettempdir()) / "dnb-parallel"
UPLOAD_MAX_AGE = 24 * 3600
SESSION_KEY = "parallel_upload"
ZIP_FIELD = "zoho_zip"

NOT_ENDED = "Pick a month that has ended."
NO_ZIP = "Choose the Zoho backup zip."
NOT_A_BACKUP = ("This file isn't a Zoho backup zip. It needs Invoice.zip, Bill.csv, and the other files from Zoho's "
                "Backup your data.")

REPORT_HELP = {
    "trial_balance": "Trial Balance as of the month's last day.",
    "profit_and_loss": "Profit and Loss for the month.",
    "ar_aging": "A/R Aging Summary as of the month's last day.",
    "ap_aging": "A/P Aging Summary as of the month's last day.",
    "inventory_summary": "Inventory Summary as of the month's last day.",
    "inventory_valuation": "Inventory Valuation Summary as of the month's last day.",
}


def _today() -> date:
    return timezone.localdate()


def _ended_months(today: date, count: int = 24) -> list[tuple[str, str]]:
    first = today.replace(day=1)
    out = []
    for _ in range(count):
        first = (first - timedelta(days=1)).replace(day=1)
        out.append((f"{first:%Y-%m}", f"{calendar.month_name[first.month]} {first.year}"))
    return out


class ParallelForm(forms.Form):
    month = forms.ChoiceField(label="Month")
    zoho_zip = forms.FileField(required=False, label="Zoho backup zip",
                               help_text="From Zoho: Settings, Backup your data. Only the chosen month is compared.")

    def __init__(self, *args, today: date, **kwargs):
        super().__init__(*args, **kwargs)
        choices = _ended_months(today)
        self.fields["month"].choices = choices
        self.fields["month"].initial = choices[0][0]
        for kind, spec in REPORTS.items():
            self.fields[kind] = forms.FileField(required=False, label=f"Zoho {spec.label}",
                                                help_text=f"{REPORT_HELP[kind]} CSV. Optional.")

    def clean_month(self):
        value = self.data.get("month", "")
        try:
            year, month = (int(x) for x in value.split("-"))
            first = date(year, month, 1)
        except ValueError:
            raise forms.ValidationError(NOT_ENDED) from None
        if first >= _today().replace(day=1):
            raise forms.ValidationError(NOT_ENDED)
        return first

    def full_clean(self):
        # The month list only holds ended months; a month outside it gets the plain-language message, not Django's.
        super().full_clean()
        if "month" in self.errors:
            self.errors["month"] = self.error_class([NOT_ENDED])


# ---- uploads kept between a column question and the next run ----
def _clean_old_uploads():
    if not UPLOAD_ROOT.is_dir():
        return
    cutoff = time.time() - UPLOAD_MAX_AGE
    for folder in UPLOAD_ROOT.iterdir():
        if folder.is_dir() and folder.stat().st_mtime < cutoff:
            shutil.rmtree(folder, ignore_errors=True)


def _upload_dir(request, create: bool) -> Path | None:
    token = request.session.get(SESSION_KEY, "")
    folder = UPLOAD_ROOT / token if token and token.isalnum() else None
    if folder is not None and folder.is_dir():
        return folder
    if not create:
        return None
    token = secrets.token_hex(16)
    request.session[SESSION_KEY] = token
    folder = UPLOAD_ROOT / token
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _discard_uploads(request):
    folder = _upload_dir(request, create=False)
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
    request.session.pop(SESSION_KEY, None)


def _store(request) -> dict[str, tuple[Path, str]]:
    """Saves new uploads beside any kept from the last try. field -> (path, original file name)."""
    folder = _upload_dir(request, create=True)
    for field, upload in request.FILES.items():
        if field != ZIP_FIELD and field not in REPORTS:
            continue
        for old in folder.glob(f"{field}--*"):
            old.unlink()
        safe = "".join(ch for ch in Path(upload.name).name if ch.isalnum() or ch in "._- ")[:120] or "file"
        with open(folder / f"{field}--{safe}", "wb") as out:
            for chunk in upload.chunks():
                out.write(chunk)
    kept = {}
    for path in folder.iterdir():
        field, _, name = path.name.partition("--")
        kept[field] = (path, name)
    return kept


# ---- views ----
def _chosen(request, kind: str) -> tuple[dict[str, str], bool]:
    saved = ReportColumns.objects.filter(report=kind).first()
    chosen = dict(saved.columns) if saved else {}
    posted = {role: request.POST.get(f"col_{kind}_{role}", "").strip() for role in REPORTS[kind].columns}
    posted = {role: value for role, value in posted.items() if value}
    if posted:
        chosen.update(posted)
    return chosen, bool(posted)


@login_required
def parallel_list(request):
    require_admin(request.user)
    checks = ParallelCheck.objects.select_related("run_by")
    return render(request, "migration/parallel_list.html", {"checks": checks, "nav_active": "parallel"})


@login_required
def parallel_new(request):
    require_admin(request.user)
    today = _today()
    if request.method != "POST":
        _discard_uploads(request)
        return render(request, "migration/parallel_new.html",
                      {"form": ParallelForm(today=today), "nav_active": "parallel"})
    _clean_old_uploads()
    form = ParallelForm(request.POST, request.FILES, today=today)
    kept = _store(request)
    context = {"form": form, "nav_active": "parallel", "kept": {k: v[1] for k, v in kept.items()}}
    if not form.is_valid():
        return render(request, "migration/parallel_new.html", context)
    if ZIP_FIELD not in kept:
        context["errors"] = [NO_ZIP]
        return render(request, "migration/parallel_new.html", context)
    try:
        export = read_export(kept[ZIP_FIELD][0])
    except (zipfile.BadZipFile, ExportError, OSError, UnicodeDecodeError, ValueError):
        context["errors"] = [NOT_A_BACKUP]
        return render(request, "migration/parallel_new.html", context)

    reports, file_names, errors, questions, remember = {}, {}, [], [], {}
    for kind in REPORTS:
        if kind not in kept:
            continue
        path, name = kept[kind]
        file_names[kind] = name
        chosen, posted = _chosen(request, kind)
        try:
            reports[kind] = read_report(kind, path.read_bytes(), name, chosen)
        except MissingColumns as exc:
            errors.append(str(exc))
            questions.append({"kind": kind, "label": REPORTS[kind].label, "found": exc.found, "roles": [
                {"role": role, "label": ROLE_LABELS[role], "name": f"col_{kind}_{role}",
                 "value": chosen.get(role, "")} for role in exc.missing]})
            continue
        except UnicodeDecodeError:
            errors.append(f"Couldn't read {name}: it isn't a CSV file.")
            continue
        if posted:
            remember[kind] = chosen
    if errors:
        context.update(errors=errors, questions=questions)
        return render(request, "migration/parallel_new.html", context)

    start = form.cleaned_data["month"]
    end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
    try:
        checks = parallel.report_check(start, end, reports, file_names=file_names)
    except ReportError as exc:
        context["errors"] = [str(exc)]
        return render(request, "migration/parallel_new.html", context)
    documents = parallel.document_check(export, start, end)
    for kind, columns in remember.items():
        ReportColumns.objects.update_or_create(report=kind, defaults={"columns": columns})
    files = {"zip": kept[ZIP_FIELD][1], "reports": file_names}
    result = parallel.build_result(start, end, documents, checks, files)
    check = ParallelCheck.objects.create(month=start, run_by=request.user, status=parallel.status_of(result),
                                         result=result)
    _discard_uploads(request)
    return redirect(reverse("books:parallel-detail", args=[check.pk]))


@login_required
@pdf_export
def parallel_detail(request, pk):
    require_admin(request.user)
    check = get_object_or_404(ParallelCheck.objects.select_related("run_by"), pk=pk)
    pdf = getattr(request, "report_pdf", False)
    result = dict(check.result)
    result["reports"] = [{**c, "matching": sum(1 for row in c["rows"] if row["matches"])} for c in result["reports"]]
    context = {"check": check, "r": result, "nav_active": "parallel", "pdf": pdf,
               "month_label": f"{calendar.month_name[check.month.month]} {check.month.year}"}
    if pdf:
        from core.company import logo_uri

        context.update(pdf_logo_uri=logo_uri(),
                       pdf_font_uri=(settings.BASE_DIR / "core" / "static" / "core" / "fonts").as_uri())
    return render(request, "migration/parallel_detail.html", context)


# ---- cutover checklist ----
@login_required
def cutover_page(request):
    from django.http import Http404

    from migration import cutover
    from migration.models import CutoverStep

    require_admin(request.user)
    if request.method == "POST":
        key = request.POST.get("tick", "")
        if key not in cutover.STEP_KEYS:
            raise Http404
        step, _ = CutoverStep.objects.get_or_create(key=key)
        step.done, step.done_by, step.done_at = True, request.user, timezone.now()
        step.note = request.POST.get("note", "").strip()
        step.save()
        return redirect(reverse("books:cutover"))
    checks = cutover.checks()
    return render(request, "migration/cutover.html", {
        "checks": checks, "steps": cutover.steps(), "banner": cutover.banner(),
        "ready": cutover.banner() == "Ready to cancel Zoho.", "nav_active": "cutover"})


@login_required
def cutover_untick(request, key):
    from django.http import Http404

    from migration import cutover
    from migration.models import CutoverStep

    require_admin(request.user)
    if key not in cutover.STEP_KEYS:
        raise Http404
    step = get_object_or_404(CutoverStep, key=key, done=True)
    label = dict(cutover.STEPS)[key]
    error = ""
    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        if not reason:
            error = "Enter a reason."
        else:
            step.done, step.untick_reason = False, reason
            step.save(update_fields=["done", "untick_reason"])
            return redirect(reverse("books:cutover"))
    return render(request, "migration/cutover_untick.html",
                  {"step": step, "label": label, "error": error, "nav_active": "cutover"})
