from django import template

register = template.Library()


@register.filter
def blank_choice(name: str) -> str:
    """What a dropdown's empty first choice says instead of Django's "---------", from the field name."""
    name = (name or "").rsplit("-", 1)[-1]
    if name == "customer":
        return "Choose a customer"
    if name == "vendor":
        return "Choose a vendor"
    if name.endswith("account") or name == "paid_from":
        return "Choose an account"
    if name == "category":
        return "No category"
    return "Choose one"
