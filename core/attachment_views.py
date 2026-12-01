from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import attachments
from .attachments import AttachmentError
from .models import Attachment
from .roles import is_admin


def _next(request) -> str:
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()},
                                                  require_https=request.is_secure()) and target.startswith("/"):
        return target
    return "/"


@login_required
@require_POST
def add(request, kind, pk):
    model = attachments.model_for(kind)
    if model is None:
        raise Http404("No such record.")
    obj = get_object_or_404(model, pk=pk)
    try:
        a = attachments.add(obj, request.FILES.get("file"), user=request.user)
    except AttachmentError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Added {a.name}.")
    return redirect(_next(request))


@login_required
def open_file(request, pk):
    a = get_object_or_404(Attachment, pk=pk)
    if a.removed_at and not is_admin(request.user):
        raise Http404("No such file.")
    try:
        handle = a.file.open("rb")
    except FileNotFoundError:
        raise Http404("The file is missing from the server.") from None
    resp = FileResponse(handle, content_type=a.mime, as_attachment=False, filename=a.name)
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


@login_required
def remove(request, pk):
    a = get_object_or_404(Attachment, pk=pk, removed_at__isnull=True, object_id__isnull=False)
    if not is_admin(request.user):
        raise PermissionDenied("Only an admin can remove an attachment.")
    context = {"attachment": a, "next": _next(request), "reason": "", "error": ""}
    if request.method == "POST":
        try:
            attachments.remove(a, user=request.user, reason=request.POST.get("reason", ""))
        except AttachmentError as exc:
            context.update(error=str(exc), reason=request.POST.get("reason", ""))
            return render(request, "core/attachment_remove.html", context)
        messages.success(request, f"Removed {a.name}.")
        return redirect(_next(request))
    return render(request, "core/attachment_remove.html", context)


@login_required
def link_page(request, token):
    """The page an upload link opens. Ported from PR #45 (spec 2026-11-08 section 5.2)."""
    from . import upload_links as links
    from .models import AttachmentSource, UploadLink

    link = get_object_or_404(UploadLink.objects.select_related("pending_change"), token=token)
    error = links.problem(link, request.user)
    added, refused = [], []
    if request.method == "POST" and not error:
        record = links.resolve_record(link)
        files = request.FILES.getlist("files")
        if not files:
            refused.append(("", "Choose a file to add."))
        for f in files:
            try:
                a = attachments.store(record, f, user=request.user, source=AttachmentSource.CLAUDE_LINK, link=link)
            except AttachmentError as exc:
                refused.append((f.name, str(exc)))
                continue
            number = getattr(record, "number", "") if record is not None else ""
            added.append(f"Added {a.name} to {number}." if record is not None
                         else f"Added {a.name}. Go back to Claude and confirm the change.")
    return render(request, "core/upload_link.html", {
        "link": link, "error": error, "heading": "" if error == links.SOMEONE_ELSE else links.heading(link),
        "added": added, "refused": refused,
    })
