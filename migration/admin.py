from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import CutoverStep, ImportRun, ParallelCheck, ReportColumns, ZohoRecord


class ImportRunAdmin(ReadOnlyAdmin):
    list_display = ("started_at", "dry_run", "succeeded", "export_name")
    readonly_fields = ("summary",)


admin.site.register(ZohoRecord, ReadOnlyAdmin)
admin.site.register(ImportRun, ImportRunAdmin)
admin.site.register(ParallelCheck, ReadOnlyAdmin)
admin.site.register(ReportColumns, ReadOnlyAdmin)
admin.site.register(CutoverStep, ReadOnlyAdmin)
