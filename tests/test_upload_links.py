"""Upload links from Claude (ported from PR #45): the page, files held until confirm, cleanup, and the MCP tools."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone
from mcp.server.mcpserver.exceptions import ToolError

from core import attachments, upload_links as links
from core.models import Attachment, AttachmentSource, UploadLink
from mcpserver import read, write
from mcpserver.models import PendingChange
from mcpserver.runtime import run
from purchasing.models import Bill
from purchasing.posting.bills import BillExpenseSpec, create_bill
from tests.test_mcp import books, clerk, ctx_for, owner  # noqa: F401  (shared fixtures)

D = Decimal
PDF = b"%PDF-1.4\n% receipt\n"
JPEG = b"\xff\xd8\xff\xe0photo"


@pytest.fixture(autouse=True)
def app_url(settings, tmp_path):
    settings.DNB_APP_URL = "https://books.example.com"
    settings.MEDIA_ROOT = tmp_path / "media"


def pending(user, tool="create_bill", minutes=15, **payload):
    return PendingChange.objects.create(
        id=f"pc-{PendingChange.objects.count() + 1}", user=user, tool=tool,
        payload={"input": payload or {"vendor": "Acme Supply"}, "flags": {}},
        expires_at=timezone.now() + timedelta(minutes=minutes))


def upload(client, link, *files):
    return client.post(f"/attach/{link.token}/", {"files": list(files)})


@pytest.fixture
def bill(books, owner):
    return create_bill(vendor=books.vendor, date=date(2026, 11, 2), vendor_invoice_number="R-1", user=owner,
                       expense_lines=[BillExpenseSpec(books.freight, D("40.00"))])


# ---- links and the page ----

def test_url_and_lifetime(owner):
    link = links.make_link(owner, pending_change=pending(owner))
    assert links.url(link) == f"https://books.example.com/attach/{link.token}/"
    assert len(link.token) >= 40 and link.expires_at - link.created_at == timedelta(minutes=60)


def test_make_link_needs_exactly_one_purpose(owner, bill):
    with pytest.raises(ValueError):
        links.make_link(owner)
    with pytest.raises(ValueError):
        links.make_link(owner, pending_change=pending(owner), record=bill)


def test_page_needs_sign_in_and_unknown_token_is_404(client, owner):
    link = links.make_link(owner, pending_change=pending(owner))
    resp = client.get(f"/attach/{link.token}/")
    assert resp.status_code == 302 and "/accounts/login/" in resp["Location"]
    client.force_login(owner)
    assert client.get("/attach/not-a-token/").status_code == 404


def test_someone_elses_link(client, owner, clerk):
    link = links.make_link(owner, pending_change=pending(owner))
    client.force_login(clerk)
    html = client.get(f"/attach/{link.token}/").content.decode()
    assert "This upload link belongs to someone else." in html and 'type="file"' not in html
    upload(client, link, SimpleUploadedFile("a.pdf", PDF))
    assert not Attachment.objects.exists()


def test_expired_link(client, owner):
    link = links.make_link(owner, pending_change=pending(owner))
    UploadLink.objects.filter(pk=link.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
    client.force_login(owner)
    assert "This upload link expired. Ask Claude for a new one." in client.get(f"/attach/{link.token}/").content.decode()
    upload(client, link, SimpleUploadedFile("a.pdf", PDF))
    assert not Attachment.objects.exists()


def test_preview_expired_without_confirm(client, owner):
    link = links.make_link(owner, pending_change=pending(owner, minutes=-1))
    client.force_login(owner)
    html = client.get(f"/attach/{link.token}/").content.decode()
    assert "That preview expired, so there&#x27;s nothing to attach to. Ask Claude for it again." in html


@pytest.mark.parametrize("tool,payload,heading", [
    ("create_bill", {"vendor": "Acme Supply"}, "Attach files to the bill for Acme Supply (preview, not saved yet)"),
    ("receive_payment", {"customer": "Oak Builders"},
     "Attach files to the payment from Oak Builders (preview, not saved yet)"),
    ("pay_bills", {"vendor": "Acme Supply"}, "Attach files to the payment to Acme Supply (preview, not saved yet)"),
])
def test_heading_for_a_preview(client, owner, tool, payload, heading):
    link = links.make_link(owner, pending_change=pending(owner, tool=tool, **payload))
    client.force_login(owner)
    assert heading in client.get(f"/attach/{link.token}/").content.decode()


def test_files_are_held_before_confirm(client, owner):
    link = links.make_link(owner, pending_change=pending(owner))
    client.force_login(owner)
    html = upload(client, link, SimpleUploadedFile("receipt.pdf", PDF), SimpleUploadedFile("x.txt", b"no")).content.decode()
    assert "Added receipt.pdf. Go back to Claude and confirm the change." in html
    assert "x.txt: Only PDF, PNG, and JPEG files can be added." in html
    (a,) = Attachment.objects.all()
    assert a.object_id is None and a.upload_link == link and a.source == AttachmentSource.CLAUDE_LINK


def test_link_for_a_record_attaches_directly(client, owner, bill):
    link = links.make_link(owner, record=bill)
    client.force_login(owner)
    html = upload(client, link, SimpleUploadedFile("IMG_1.jpg", JPEG)).content.decode()
    assert f"Added IMG_1.jpg to {bill.number}." in html and f"Attach files to {bill.number}" in html
    assert [a.name for a in attachments.for_object(bill)] == ["IMG_1.jpg"]


def test_after_confirm_files_go_to_the_document(client, owner, bill):
    change = pending(owner)
    link = links.make_link(owner, pending_change=change)
    PendingChange.objects.filter(pk=change.pk).update(used_at=timezone.now(), document=bill.number)
    client.force_login(owner)
    upload(client, link, SimpleUploadedFile("late.pdf", PDF))
    assert [a.name for a in attachments.for_object(bill)] == ["late.pdf"]


def test_clean_uploads_deletes_only_expired_held_files(client, owner, bill, settings):
    stale = links.make_link(owner, pending_change=pending(owner))
    live = links.make_link(owner, pending_change=pending(owner))
    client.force_login(owner)
    upload(client, stale, SimpleUploadedFile("old.pdf", PDF))
    upload(client, live, SimpleUploadedFile("new.pdf", b"%PDF-1.4 other"))
    attachments.add(bill, SimpleUploadedFile("kept.pdf", b"%PDF-1.4 kept"), user=owner)
    PendingChange.objects.filter(pk=stale.pending_change_id).update(expires_at=timezone.now() - timedelta(minutes=1))
    old_path = settings.MEDIA_ROOT / Attachment.objects.get(name="old.pdf").file.name
    call_command("clean_uploads")
    assert sorted(Attachment.objects.values_list("name", flat=True)) == ["kept.pdf", "new.pdf"]
    assert not old_path.exists()


def test_scheduler_runs_clean_uploads(settings):
    from datetime import datetime

    from backup.management.commands.run_scheduler import upcoming_jobs

    assert "clean_uploads" in {c for _, c in upcoming_jobs(datetime(2026, 12, 1, 0, 0))}


# ---- MCP ----

def bill_preview(user, books):
    return run(ctx_for(user), "create_bill", write.preview, operation="create_bill", payload={
        "vendor": books.vendor.name, "vendor_invoice_number": "R-9", "date": "2026-11-20",
        "expense_lines": [{"account": "6150", "amount": "12.00"}]})


def test_bill_preview_has_link_and_confirm_attaches(client, owner, books):
    p = bill_preview(owner, books)
    assert p["upload_link"].startswith("https://books.example.com/attach/")
    assert p["attach_note"] == f"To attach the bill or receipt, open this link: {p['upload_link']}"
    token = p["upload_link"].rstrip("/").rsplit("/", 1)[-1]
    client.force_login(owner)
    client.post(f"/attach/{token}/", {"files": [SimpleUploadedFile("receipt.pdf", PDF)]})
    done = run(ctx_for(owner), "confirm_change", write.confirm, confirmation_id=p["confirmation_id"])
    bill = Bill.objects.get(number=done["document"])
    assert done["done"] == f"Saved {bill.number} with 1 file attached."
    assert [a.name for a in attachments.for_object(bill)] == ["receipt.pdf"]


def test_confirm_without_files_says_when_the_link_ends(owner, books):
    p = bill_preview(owner, books)
    done = run(ctx_for(owner), "confirm_change", write.confirm, confirmation_id=p["confirmation_id"])
    assert done["done"].startswith(f"Saved {done['document']}. No files attached yet; the upload link works until ")


def test_links_off_without_app_url(owner, books, bill, settings):
    settings.DNB_APP_URL = ""
    p = bill_preview(owner, books)
    assert "upload_link" not in p and p["attach_note"] == "Upload links are off. An admin can set DNB_APP_URL."
    with pytest.raises(ToolError, match="Upload links are off. An admin can set DNB_APP_URL."):
        run(ctx_for(owner), "attach_file", write.attach_file, document=bill.number)


def test_other_previews_have_no_link(owner, books):
    p = run(ctx_for(owner), "create_invoice", write.preview, operation="create_invoice",
            payload={"customer": books.customer.name, "lines": [{"sku": "SVC", "quantity": 1}]})
    assert "upload_link" not in p and "attach_note" not in p


def test_attach_file_for_an_existing_document(owner, bill):
    out = run(ctx_for(owner), "attach_file", write.attach_file, document=bill.number.lower())
    link = UploadLink.objects.get()
    assert out["upload_link"] == links.url(link) and link.record == bill
    assert out["note"] == f"Open this link to attach files to {bill.number}."
    with pytest.raises(ToolError, match="No document has the number BILL-99999."):
        run(ctx_for(owner), "attach_file", write.attach_file, document="BILL-99999")


def test_get_bill_lists_attachments(owner, bill):
    a = attachments.add(bill, SimpleUploadedFile("vendor.pdf", PDF), user=owner)
    removed = attachments.add(bill, SimpleUploadedFile("wrong.pdf", b"%PDF-1.4 w"), user=owner)
    attachments.remove(removed, user=owner, reason="Wrong")
    out = run(ctx_for(owner), "get_bill", read.get_bill, number=bill.number)
    assert [x["name"] for x in out["attachments"]] == [a.name]
    assert out["attachments"][0]["type"] == "PDF" and out["attachments"][0]["uploaded_by"] == owner.get_username()
