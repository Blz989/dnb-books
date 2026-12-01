"""Upload links (ported from PR #45, spec 2026-11-08 sections 5.2 and 6): Claude hands the person a link, the
person uploads, and the files join the record.

A link made for a preview holds its files (no record) until confirm_change attaches them. After the confirm,
or for a link made for an existing record, files go straight onto the record."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from .models import Attachment, UploadLink

LINK_LIFETIME = timedelta(minutes=60)
LINK_OFF = "Upload links are off. An admin can set DNB_APP_URL."
SOMEONE_ELSE = "This upload link belongs to someone else."
EXPIRED = "This upload link expired. Ask Claude for a new one."
PREVIEW_EXPIRED = "That preview expired, so there's nothing to attach to. Ask Claude for it again."


def tool_models() -> dict:
    """Previews that offer an upload link, and the model of the document each one saves."""
    from purchasing.models import Bill, VendorPayment
    from sales.models import Payment

    return {"create_bill": Bill, "receive_payment": Payment, "pay_bills": VendorPayment}


def enabled() -> bool:
    return bool(settings.DNB_APP_URL)


def make_link(user, *, pending_change=None, record=None) -> UploadLink:
    if (pending_change is None) == (record is None):
        raise ValueError("An upload link is for a preview or for a record, not both or neither.")
    now = timezone.now()
    link = UploadLink(token=secrets.token_urlsafe(32), user=user, pending_change=pending_change,
                      created_at=now, expires_at=now + LINK_LIFETIME)
    if record is not None:
        link.content_type = ContentType.objects.get_for_model(record)
        link.object_id = record.pk
    link.save()
    return link


def url(link: UploadLink) -> str:
    return f"{settings.DNB_APP_URL}/attach/{link.token}/"


def resolve_record(link: UploadLink):
    """The record files go to now, or None while the preview is not confirmed (files are held)."""
    if link.object_id is not None:
        return link.record
    change = link.pending_change
    if change is None or not change.document:
        return None
    model = tool_models().get(change.tool)
    return model.objects.filter(number=change.document).first() if model else None


def problem(link: UploadLink, user, now=None) -> str:
    """Why this link can't take files right now, or "" when it can."""
    now = now or timezone.now()
    if link.user_id != user.pk:
        return SOMEONE_ELSE
    if now >= link.expires_at:
        return EXPIRED
    change = link.pending_change
    if link.object_id is None and (change is None or (change.used_at is None and now >= change.expires_at)):
        return PREVIEW_EXPIRED
    return ""


def heading(link: UploadLink) -> str:
    record = resolve_record(link)
    if record is not None:
        return f"Attach files to {getattr(record, 'number', record)}"
    change = link.pending_change
    data = (change.payload or {}).get("input", {}) if change else {}
    tool = change.tool if change else ""
    if tool == "receive_payment":
        return f"Attach files to the payment from {data.get('customer', '')} (preview, not saved yet)"
    if tool == "pay_bills":
        return f"Attach files to the payment to {data.get('vendor', '')} (preview, not saved yet)"
    return f"Attach files to the bill for {data.get('vendor', '')} (preview, not saved yet)"


def attach_held(pending_change, record) -> int:
    """Give every file held on this change's links its record. Runs inside confirm_change's transaction."""
    held = Attachment.objects.filter(upload_link__pending_change=pending_change, object_id__isnull=True,
                                     removed_at__isnull=True)
    return held.update(content_type=ContentType.objects.get_for_model(record), object_id=record.pk)


def clean_expired(now=None) -> int:
    """Delete files held for previews that expired unconfirmed. They were never attached to anything."""
    now = now or timezone.now()
    held = (Attachment.objects.filter(object_id__isnull=True, upload_link__isnull=False, removed_at__isnull=True)
            .select_related("upload_link__pending_change"))
    removed = 0
    for a in held:
        change = a.upload_link.pending_change
        if change is not None and (change.used_at is not None or now < change.expires_at):
            continue
        stored = a.file
        a.delete()
        stored.delete(save=False)
        removed += 1
    return removed
