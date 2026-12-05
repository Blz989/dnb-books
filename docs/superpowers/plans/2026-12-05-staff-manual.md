# Staff manual with screenshots: plan

Spec: `docs/superpowers/specs/2026-12-05-staff-manual-design.md`.
PR title: "Staff manual with screenshots"

## Global Constraints
- No new dependencies: Django templates for the text, WeasyPrint (already used) for the PDF, the container's Playwright for screenshots.
- Screenshots are never committed; `build/` is gitignored.
- The demo database is a throwaway file; the build never touches `data/`.

## Review Focus
- Every step matches the screen it shows.
- The build fails on a missing screenshot.

## Task 1: Build command
Interfaces:
```python
# core/management/commands/build_manual.py
# manage.py build_manual --shots DIR --out FILE.html [--pdf FILE.pdf]
# Renders manual/manual.html with {"shots": {name: data URI}}; a {% shot "name" "caption" %} tag places each one.
# CommandError listing every name used by the template with no DIR/name.jpg.
```
- [x] Failing tests `tests/test_build_manual.py`: renders with dummy images and embeds them; a missing image stops the build and names it; the PDF is written; every shot the template uses is in the capture script's list.
- [x] Implement the command, the `shot` tag, and a first manual skeleton.
- [x] Commit: `Build the staff manual from a template and screenshots`

## Task 2: Capture script and the manual's text
- [x] `scripts/manual_shots.mjs <base_url> <out_dir>`: signs in as the demo user and saves each named screen as JPEG.
- [x] `scripts/build_manual.sh`: fresh demo database, server on a spare port, capture, build HTML and PDF into `build/manual/`, stop the server.
- [x] Write the chapters: Getting started, Customers and sales, Vendors and purchases, Items and stock, Banking, Reports, Month end, Attachments and Claude, Admin.
- [x] Build it, read every page against its screenshot, and send the PDF and a few pages as screenshots.
- [x] Commit: `Staff manual: capture script and chapters`

## Task 3: Docs
- [ ] README: how to rebuild the manual; CLAUDE.md entry.
- [ ] Commit: `Docs: staff manual`
