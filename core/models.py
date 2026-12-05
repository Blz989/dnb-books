import os
import uuid

from auditlog.registry import auditlog
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone


def attachment_path(instance, filename: str) -> str:
    """attachments/<yyyy>/<mm>/<random><ext>: the original name is kept on the record, never in the path."""
    ext = os.path.splitext(filename)[1].lower()[:10]
    now = timezone.localtime()
    return f"attachments/{now:%Y}/{now:%m}/{uuid.uuid4().hex}{ext}"


class AttachmentSource(models.TextChoices):
    APP = "APP", "App"
    CLAUDE_LINK = "CLAUDE_LINK", "From Claude"


class Attachment(models.Model):
    """One file on one record. Removing only marks it (who, when, why); the file is never deleted. A file uploaded
    through an upload link for a preview has no record until the change is confirmed."""
    content_type = models.ForeignKey(ContentType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    object_id = models.PositiveIntegerField(null=True, blank=True)
    record = GenericForeignKey("content_type", "object_id")
    file = models.FileField(upload_to=attachment_path, max_length=200)
    name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    mime = models.CharField(max_length=50)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=12, choices=AttachmentSource.choices, default=AttachmentSource.APP)
    upload_link = models.ForeignKey("UploadLink", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="attachments")
    removed_at = models.DateTimeField(null=True, blank=True)
    removed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+")
    removed_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["uploaded_at", "id"]
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return self.name


class UploadLink(models.Model):
    """A one-time page for adding files from Claude: for a previewed change, or for an existing record."""
    token = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    pending_change = models.ForeignKey("mcpserver.PendingChange", null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="upload_links")
    content_type = models.ForeignKey(ContentType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    object_id = models.PositiveIntegerField(null=True, blank=True)
    record = GenericForeignKey("content_type", "object_id")
    created_at = models.DateTimeField()
    expires_at = models.DateTimeField()


auditlog.register(Attachment, exclude_fields=["file"])


class ListPreference(models.Model):
    """One user's columns and last sort on one list screen. A display choice, so not audited."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="list_preferences")
    list_key = models.CharField(max_length=40)
    columns = models.JSONField(default=list, blank=True)
    sort = models.CharField(max_length=40, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "list_key"], name="one_list_preference_per_user")]


class SignInFailure(models.Model):
    """One failed sign-in. core.signin limits tries per username and per address from these rows."""

    username = models.CharField(max_length=150, db_index=True)  # as typed, lowercased and trimmed
    address = models.CharField(max_length=64, db_index=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]
        verbose_name = "sign-in failure"
