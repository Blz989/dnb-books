from django import template
from django.utils import timezone
from django.utils.html import format_html

from core.doc_status import TAGS, doc_status

register = template.Library()


@register.simple_tag
def status_tag(doc, balance):
    """The tag for an invoice or bill: Void, Overdue, Paid, or Open."""
    label = doc_status(doc.status, balance, doc.due_date, timezone.localdate())
    return format_html('<span class="{}">{}</span>', TAGS[label], label)
