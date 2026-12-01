# Upload links from Claude and kept removals, ported from PR #45: design

Status: the owner chose "Port the useful parts" on 2026-12-01; in review.

PR #45 (spec `2026-11-08-attachments-design.md`, approved 2026-11-08, never merged) built a separate `attachments` app. PR #60 then merged attachments in `core` (`core.Attachment`, 11 record types). The two can't both land. This change closes #45 and brings its still-useful parts onto `core.Attachment`, following the #45 spec's rules and messages where noted. Everything else in #45 is dropped.

## Ported

### 1. Removal keeps the file, with a reason (#45 spec 4.2, 5.1)
- Remove (admin only) needs a reason: "Enter a reason for removing this file."
- Nothing is deleted. The attachment gets `removed_at`, `removed_by`, `removed_reason`, leaves the panel, and shows under "Removed files (n)" for admins with who, when, and why. The file stays on disk and in backups.
- This replaces the #60 rule that removing deletes the stored file.

### 2. "From Claude" tag (#45 spec 3, 5.1)
`Attachment.source` is App or From Claude. Files uploaded through an upload link show "From Claude" in the panel.

### 3. Upload links (#45 spec 5.2, 6)
- New model `core.UploadLink`: token (32 random bytes, URL-safe), user, pending change (nullable), target (nullable), created and expiry times. A link works for 60 minutes.
- `create_bill`, `receive_payment`, and `pay_bills` previews include `upload_link`, its expiry, and "To attach the bill or receipt, open this link: {url}". Files uploaded before the confirm are held (no record yet); `confirm_change` attaches them in the same transaction and says "Saved BILL-00045 with 1 file attached." With none yet: "Saved BILL-00045. No files attached yet; the upload link works until {time}." Files uploaded after the confirm go straight onto the saved document.
- New tool `attach_file(document)`: a link for an existing document. It accepts any numbered document the panel supports (invoice, sales order, credit note, customer payment, bill, purchase order, vendor credit, vendor payment). This widens #45, which allowed bills and payments only, because the panel already covers these. It needs no confirm, since adding a file changes no figures. Unknown number: "No document has the number {number}."
- Link page `/attach/<token>/` on the main app, behind the normal sign-in. It accepts several files at once with the same checks as the panel. Messages, from the #45 spec:
  - Added, held: "Added receipt.jpg. Go back to Claude and confirm the change."
  - Added, to a document: "Added receipt.jpg to BILL-00045."
  - "This upload link expired. Ask Claude for a new one."
  - "This upload link belongs to someone else."
  - "That preview expired, so there's nothing to attach to. Ask Claude for it again."
  - An unknown token is a 404.
- Links need `DNB_APP_URL` (like `https://books.lopezhome.casa`). Without it, previews say "Upload links are off. An admin can set DNB_APP_URL." and `attach_file` refuses with the same message.
- The scheduler runs `clean_uploads` daily: files held for previews that expired unconfirmed are deleted, with their disk files. They were never attached to anything.

### 4. Claude can see what is attached
`get_bill` and `get_invoice` list active attachments: name, type, size, when, and who.

### 5. CLAUDE.md
Step 2 of "How to execute the current plan" says to run plans in the session without the superpowers plugin, as the owner told the #45 session.

## Dropped from #45
- The separate `attachments` app and its model: `core.Attachment` is used.
- Off-site media backup as separate encrypted files and the media manifest: `main` already puts uploaded files inside every backup archive.
- The restore drill's file checksum check (tied to the dropped manifest). Worth its own change later if wanted.
- #45's 10-files-per-document limit and duplicate-file refusal, and its type and size messages: the merged #60 rules and messages stay as they are.

## Owner set-up
1. `.env`: `DNB_APP_URL=https://books.lopezhome.casa`, then `docker compose up -d --build`.
2. Anyone besides the owner who will use upload links must be allowed by the Cloudflare Access policy for `books.lopezhome.casa`.
3. From Claude on the iPhone: preview a bill, open the link, attach a photo, confirm, and check that it shows on the bill as a JPEG. (HEIC is refused; supporting it would be a separate change.)
