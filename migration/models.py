from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class ZohoRecord(models.Model):
    """Traces one Zoho row (by its Zoho ID) to the document or entry it became."""

    kind = models.CharField(max_length=40)
    zoho_id = models.CharField(max_length=100)
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.PositiveBigIntegerField()
    target = GenericForeignKey("content_type", "object_id")

    class Meta:
        unique_together = (("kind", "zoho_id"),)

    def __str__(self):
        return f"{self.kind} {self.zoho_id}"


class ImportRun(models.Model):
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    dry_run = models.BooleanField(default=False)
    export_name = models.CharField(max_length=255, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    summary = models.JSONField(default=dict, blank=True)
    report_pdf = models.FileField(upload_to="migration/", blank=True)
    succeeded = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.export_name} {self.started_at:%Y-%m-%d %H:%M}"


class ParallelCheck(models.Model):
    """One parallel month check: Zoho's backup and reports compared with the books for a month (result kept,
    files not)."""

    class Status(models.TextChoices):
        PASSED = "passed", "Passed"
        DIFFERENCES = "differences", "Differences"
        INCOMPLETE = "incomplete", "Incomplete"

    month = models.DateField()  # first day of the month
    run_at = models.DateTimeField(auto_now_add=True)
    run_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=12, choices=Status.choices)
    result = models.JSONField(default=dict)

    class Meta:
        ordering = ["-run_at", "-id"]

    def __str__(self):
        return f"{self.month:%Y-%m} {self.get_status_display()}"


class ReportColumns(models.Model):
    """The columns an admin picked for a Zoho report whose headings weren't recognized (role -> column)."""

    report = models.CharField(max_length=30, unique=True)
    columns = models.JSONField(default=dict)

    def __str__(self):
        return self.report


class CutoverStep(models.Model):
    """A step of the cutover done by hand (migration.cutover.STEPS), ticked by an admin."""

    key = models.CharField(max_length=30, unique=True)
    done = models.BooleanField(default=False)
    done_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    done_at = models.DateTimeField(null=True, blank=True)
    note = models.TextField(blank=True)
    untick_reason = models.TextField(blank=True)

    def __str__(self):
        return self.key
