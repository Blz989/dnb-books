"""Files kept with a record (spec 1). Anyone signed in adds; only an admin removes."""
from dataclasses import dataclass

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from .models import Attachment, AttachmentSource
from .roles import is_admin

MAX_BYTES = 10 * 1024 * 1024


class AttachmentError(Exception):
    pass


@dataclass(frozen=True)
class Kind:
    model: str  # app_label.ModelName


# kind (used in URLs) -> model. Every page in spec 1.1.
KINDS: dict[str, Kind] = {
    "invoice": Kind("sales.Invoice"),
    "sales-order": Kind("sales.SalesOrder"),
    "credit-note": Kind("sales.CreditNote"),
    "payment": Kind("sales.Payment"),
    "bill": Kind("purchasing.Bill"),
    "purchase-order": Kind("purchasing.PurchaseOrder"),
    "vendor-credit": Kind("purchasing.VendorCredit"),
    "vendor-payment": Kind("purchasing.VendorPayment"),
    "journal-entry": Kind("ledger.JournalEntry"),
    "customer": Kind("contacts.Customer"),
    "vendor": Kind("contacts.Vendor"),
}
_BY_LABEL = {k.model: name for name, k in KINDS.items()}


def kind_of(obj) -> str:
    return _BY_LABEL[obj._meta.label]


def model_for(kind: str):
    spec = KINDS.get(kind)
    return apps.get_model(spec.model) if spec else None


def sniff(head: bytes) -> str | None:
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return None


def _all_for(obj):
    return Attachment.objects.filter(
        content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk).select_related("uploaded_by")


def for_object(obj):
    """Files on a record that haven't been removed."""
    return _all_for(obj).filter(removed_at__isnull=True)


def removed_for(obj):
    return _all_for(obj).filter(removed_at__isnull=False).select_related("removed_by").order_by("-removed_at")


def check(upload) -> str:
    """The checked content type of an upload, or AttachmentError with the message to show."""
    if upload is None or not upload.size:
        raise AttachmentError("Choose a file to add.")
    if upload.size > MAX_BYTES:
        raise AttachmentError("That file is over 10 MB. Save it smaller and try again.")
    upload.seek(0)
    mime = sniff(upload.read(16))
    upload.seek(0)
    if mime is None:
        raise AttachmentError("Only PDF, PNG, and JPEG files can be added.")
    return mime


def store(obj, upload, *, user, source=AttachmentSource.APP, link=None) -> Attachment:
    """Save a checked upload. obj may be None: a file held by an upload link until its change is confirmed."""
    mime = check(upload)
    name = (upload.name or "file").replace("\\", "/").rsplit("/", 1)[-1][:255]
    return Attachment.objects.create(
        content_type=ContentType.objects.get_for_model(obj) if obj is not None else None,
        object_id=obj.pk if obj is not None else None, file=upload, name=name, size=upload.size, mime=mime,
        uploaded_by=user, source=source, upload_link=link)


def add(obj, upload, *, user) -> Attachment:
    return store(obj, upload, user=user)


def remove(attachment: Attachment, *, user, reason: str) -> None:
    """Mark a file removed. It leaves the panel and stays on disk and in backups."""
    if not is_admin(user):
        raise AttachmentError("Only an admin can remove an attachment.")
    reason = (reason or "").strip()
    if not reason:
        raise AttachmentError("Enter a reason for removing this file.")
    attachment.removed_at = timezone.now()
    attachment.removed_by = user
    attachment.removed_reason = reason[:200]
    attachment.save(update_fields=["removed_at", "removed_by", "removed_reason"])
