"""The short New customer / New vendor dialog opened from a document form."""
from django.http import JsonResponse
from django.shortcuts import render


def quick_new(request, form_class, *, word: str, action: str, **form_kwargs):
    """GET: the dialog's form as a fragment. POST: 201 with {"id", "name"}, or 400 with the fragment and errors."""
    # Its own ids: the document form behind the dialog has fields with the same names (terms).
    form = form_class(request.POST if request.method == "POST" else None, auto_id="quick_%s", **form_kwargs)
    if request.method == "POST" and form.is_valid():
        record = form.save()
        return JsonResponse({"id": record.pk, "name": record.name}, status=201)
    return render(request, "contacts/_quick_new.html", {"form": form, "word": word, "action": action},
                  status=400 if request.method == "POST" else 200)
