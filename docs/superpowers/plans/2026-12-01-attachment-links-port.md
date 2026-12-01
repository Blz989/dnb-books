# Upload links from Claude and kept removals: plan

Spec: `docs/superpowers/specs/2026-12-01-attachment-links-port-design.md`.
Added to PR #61; its title becomes "Claude tools, packing slips, and upload links from Claude".

## Global Constraints
- No new dependencies. No ledger writes.
- Reuse `core.Attachment` and `core/attachments.py`; no second attachments model.
- Existing tests pass, except where the spec changes behavior (removal now keeps the file and needs a reason; the scheduler gains `clean_uploads`). Note each change in the PR.
- Screenshots from a throwaway demo database; never `data/`.

## Review Focus
- Held files attach inside confirm_change's transaction; a link for one user can't be used by another.
- Removed files are never served to non-admins in the panel and never deleted.
- `clean_uploads` deletes only held files of previews that expired unconfirmed.

## Task 1: Kept removals and the From Claude tag
- [x] `core.Attachment`: nullable target (held files), `source`, `upload_link`, `removed_at`, `removed_by`, `removed_reason`; migration.
- [x] `remove(attachment, user, reason)`: admin, reason required, marks only. `for_object` returns active files; `removed_for` returns removed ones.
- [x] Panel: From Claude tag; Removed files (n) for admins; remove page asks for the reason.
- [x] Tests updated in `tests/test_attachments.py` for the new removal rule, plus new ones.
- [x] Screenshots: panel with a From Claude file and Removed files (admin), remove page with the reason error.
- [x] Commit: `Attachments: removing keeps the file and needs a reason; From Claude tag`

## Task 2: Upload links
- [x] `core.UploadLink`, `core/upload_links.py` (make, url, problem, resolve target, heading, attach held, clean expired), link page and URL, `clean_uploads` command and daily scheduler job, `DNB_APP_URL` setting and `.env.example`.
- [x] MCP: links in `create_bill`, `receive_payment`, `pay_bills` previews; confirm attaches held files; `attach_file` tool; attachments in `get_bill` and `get_invoice`; server instructions.
- [x] Tests `tests/test_upload_links.py`.
- [x] Screenshots: link page for a preview, for an existing bill, after upload, each error.
- [x] Commit: `Upload links from Claude`

## Task 3: Docs and PR
- [ ] README, CLAUDE.md (step 2 and source of truth), PR #61 title and body; close #45 with a comment.
- [ ] Full `uv run pytest -q`.
- [ ] Commit: `Docs: upload links from Claude`
