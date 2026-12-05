"""{% shot "name" "caption" %} for the staff manual: the screenshot named name, embedded, with its caption."""
from django import template
from django.utils.html import format_html

register = template.Library()


@register.simple_tag(takes_context=True)
def shot(context, name: str, caption: str):
    return format_html('<figure class="shot"><img src="{}" alt="{}"><figcaption>{}</figcaption></figure>',
                       context["shots"][name], caption, caption)
