# Staff manual with screenshots: design

Status: chosen by the owner on 2026-12-05 (item #7 of the improvement list). In review.

## Problem
Staff learn the app by asking. The README's task tables say where things are, but they are written for the owner and Claude, have no pictures, and mix daily work with one-time setup.

## Design
- One manual, "Using DNB Books", for the people who enter the work: sign in, sell, buy, stock, bank, reports, month end. Admin-only steps are marked "Admin".
- Each chapter is a short list of tasks. Each task is a few numbered steps naming the buttons as the screen shows them, with one screenshot of the screen.
- It includes the process notes from the posting rules review: a customer return of stock is a credit note plus a stock adjustment that adds the quantity back with the Cost of Goods Sold account on the line (not the default Shrinkage).
- Delivered as one HTML file (screenshots inside it, light/dark/auto toggle, prints cleanly) and a PDF of the same pages.
- The text lives in the repo as a template (`core/templates/manual/manual.html`). The screenshots don't: `scripts/manual_shots.mjs` captures them from a demo database made by `seed_demo`, and `manage.py build_manual` puts text and screenshots together. `scripts/build_manual.sh` runs all three steps, so the manual can be rebuilt whenever a screen changes.
- The build stops with the names of any screenshots the text uses that weren't captured, so text and pictures can't drift apart silently.

## Rules
- Steps name only buttons, links, and fields that exist. Each chapter's names are checked against the screens the capture script visits.
- Plain words, American spelling, no em dashes.
- Screenshots come from the demo database only, never the real `data/` database. The output goes to a folder that git ignores (`build/manual/`).

## Out of scope
Setup screens used once (Settings sections, Zoho import, cutover). Those stay in the README. In-app help pages.
