from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .listing import REGISTRY
from .models import ListPreference


@login_required
@require_POST
def save_columns(request, key):
    spec = REGISTRY.get(key)
    if spec is None:
        raise Http404("No list has that name.")
    nxt = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(nxt, {request.get_host()}, require_https=request.is_secure()):
        nxt = "/"
    if "reset" in request.POST:
        ListPreference.objects.filter(user=request.user, list_key=key).delete()
        messages.success(request, "Columns reset to default.")
        return redirect(nxt)
    pref = ListPreference.objects.filter(user=request.user, list_key=key).first()
    current = spec.clean_columns(pref.columns) if pref and pref.columns else spec.defaults()
    chosen = spec.clean_columns(request.POST.getlist("columns"))
    if chosen != current:
        ListPreference.objects.update_or_create(user=request.user, list_key=key, defaults={"columns": chosen})
        messages.success(request, "Columns saved.")
    return redirect(nxt)
