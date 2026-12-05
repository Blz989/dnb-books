"""Plain names and links for the document behind a journal entry (source_type / source_id)."""
from django.urls import NoReverseMatch, reverse

_LABELS = {
    "sales.invoice": ("Invoice", "sales:invoice-detail"),
    "sales.payment": ("Customer payment", "sales:payment-detail"),
    "sales.deposit": ("Deposit", "sales:deposit-detail"),
    "sales.credit_note": ("Credit note", "sales:credit-detail"),
    "sales.refund": ("Refund", "sales:refund-detail"),
    "purchasing.bill": ("Bill", "purchasing:bill-detail"),
    "purchasing.payment": ("Vendor payment", "purchasing:payment-detail"),
    "purchasing.vendor_credit": ("Vendor credit", "purchasing:credit-detail"),
    "items.movement": ("Stock movement", None),
    "items.import": ("Opening stock", None),
    "items.void": ("Stock movement void", None),
    "items.cost_revision": ("Cost correction", None),
    "banking.transfer": ("Transfer", None),
    "banking.entry": ("Bank entry", None),
}


# Stock entries point at a movement (or a cost correction of one); the movement names the document behind it.
_VIA_MOVEMENT = ("items.movement", "items.void")
_VIA_REVISION = "items.cost_revision"


def _document(source_type: str, source_id: str) -> dict | None:
    """{"label", "number", "url"} for a document type with its own page, else None."""
    label, url_name = _LABELS.get(source_type, (None, None))
    if not url_name or not source_id:
        return None
    try:
        url = reverse(url_name, args=[source_id])
    except NoReverseMatch:
        url = None
    return {"label": label, "number": source_id, "url": url}


def _behind_stock(entries) -> tuple[dict, dict]:
    """Two queries at most: movement id -> (source_type, source_id), revision id -> the same via its movement."""
    from items.models import CostRevision, StockMovement

    def ids(kinds):
        return {int(e.source_id) for e in entries if e.source_type in kinds and (e.source_id or "").isdigit()}

    movement_ids, revision_ids = ids(_VIA_MOVEMENT), ids((_VIA_REVISION,))
    movements = {pk: (st, sid) for pk, st, sid in StockMovement.objects.filter(pk__in=movement_ids)
                 .values_list("pk", "source_type", "source_id")} if movement_ids else {}
    revisions = {pk: (st, sid) for pk, st, sid in CostRevision.objects.filter(pk__in=revision_ids)
                 .values_list("pk", "movement__source_type", "movement__source_id")} if revision_ids else {}
    return movements, revisions


def describe_many(entries) -> dict[int, dict | None]:
    """entry id -> {"label", "number", "url"} for each entry's source document (None for a manual entry), in a fixed
    number of queries however many entries there are."""
    entries = list(entries)
    movements, revisions = _behind_stock(entries)
    out = {}
    for entry in entries:
        out[entry.pk] = _describe(entry, movements, revisions)
    return out


def describe(entry) -> dict | None:
    """{"label", "number", "url"} for the entry's source document, or None for a manual entry."""
    return describe_many([entry])[entry.pk]


def _describe(entry, movements, revisions) -> dict | None:
    if not entry.source_type:
        return None
    if entry.source_type.startswith("migration."):
        return {"label": "Zoho import", "number": entry.source_id, "url": None}
    sid = entry.source_id or ""
    behind = None
    if entry.source_type in _VIA_MOVEMENT and sid.isdigit():
        behind = movements.get(int(sid))
    elif entry.source_type == _VIA_REVISION and sid.isdigit():
        behind = revisions.get(int(sid))
    if behind and (doc := _document(*behind)):
        return doc
    if doc := _document(entry.source_type, sid):
        return doc
    label, _ = _LABELS.get(entry.source_type, (entry.source_type, None))
    return {"label": label, "number": entry.source_id, "url": None}
