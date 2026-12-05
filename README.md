# DNB Books

Accounting and inventory system for DNB, built to replace Zoho Books and Zoho Inventory. It runs in Docker on one Linux server, and everyone uses it from a web browser on the office network.

> **Status:** Order profitability and handling is built and tested, on top of Phase 5a (banking), Phase 4 (purchasing), Phase 3 (sales), Phase 2 (items and inventory), and Phase 1 (ledger core). The Zoho import and catch-up tools (Phase 5b) are built and tested. The UI cleanup (one Settings area, a company logo used everywhere, in-app journal entries, chart of accounts, and month close, and a Zoho-style reports layout) is ready for review, followed by year-over-year report comparisons, report PDFs, home charts, and a cash forecast, then a cash-basis P&L, SKU series, reorder points, purchase order PDFs, and an audit log screen, then use from Claude (an MCP service behind Cloudflare Access). Shared drop-ship purchase orders (several sales orders on one PO, costed oldest order first) are built and tested. A page for each bank account (dashboard, its inbox, and a register with a running balance), FIFO cost lot tracking, unpaid invoices by customer, tighter print margins, and a phone menu are ready for review. Faster pages through the Cloudflare tunnel (CSS, scripts, and fonts kept by the browser, the next page loaded while its link is hovered in Chrome and Edge, and fewer database queries on the bank inbox and item list) is ready for review. The Claude service now also covers more reads and reports, credit notes, refunds, deposits, transfers, stock adjustments, journal entries, and Admin-only voids and edits (ready for review). The review fixes (locked documents, bank inbox errors, Claude item saves, read-only admin screens, and backups that now include uploaded files such as the logo and report PDFs) are ready for review. A choice of invoice layouts in Settings (Classic and a new Modern layout with page-break rules and a customer sign-off box) and an expected delivery date on sales orders are ready for review. Admins can now delete documents the Zoho way: void an invoice or bill, then delete it; delete a sales order or purchase order once nothing open hangs on it (a fix also stops the sales order edit page from failing when a drop-ship line is removed). Deleted documents leave the lists and stay in the audit log (ready for review). Payment terms you create yourself in Settings (Net 10, Net 90, due end of month, and so on) are ready for review. An Adjustment field on bills and invoices (one signed amount to match a vendor's total or round a customer's, with Zoho's imported adjustments shown the same way) is ready for review. A Back up now button on the home screen, with a live progress bar (steps, upload MB and speed, Google rate-limit retries) and step timings for every backup, is ready for review. Attachments on documents, customers, and vendors; sales by customer and item and purchases by vendor and item reports; recurring bills and journal entries; a cash flow statement; and bad debt write-offs are ready for review. Claude tools for those features, packing slips, and upload links from Claude (with removed attachments kept and listed) are ready for review. Quick periods on reports and lists (This month, Last quarter, Year to date, and so on), sortable list columns, and columns each user can add or hide are ready for review. The UX audit fixes (a sidebar that fits a laptop, live totals and one item picker on entry forms, one clear action per bank inbox row, a clear next step on document pages, every report on the reports page, phone headers, labels, and one date format) are ready for review. The third UX audit fixes (line items as cards on a phone, a red final Void, sales order totals, true Paid and Overdue tags, one button order on document pages, a Vendor payments link, Download CSV beside Download PDF, and Status filters on invoices and bills) are ready for review. A parallel month check (Zoho's backup and month-end reports compared with the books, document by document and report by report) and a cutover checklist are ready for review, with a cross-module stress test of the books, a posting rules review and its fixes (a drop-ship reminder on Month close, ledger lines from stock that link to their invoice, bill, or vendor credit, with a Source column on the general ledger, and Return to vendor wording), and failed sign-in limits with secure cookies on HTTPS. A + New customer or + New vendor shortcut on the six document forms and a staff manual with screenshots ("Using DNB Books", HTML and PDF) are ready for review. Running in parallel with Zoho since November 2026. Zoho remains the system of record until the cutover checks in [Roadmap](#roadmap) pass.

## What it does

| Area | Covers | Phase |
|---|---|---|
| Ledger | Chart of accounts, journal entries, month close, trial balance, P&L, balance sheet, general ledger | 1 |
| Backups | Nightly encrypted off-site backup, monthly restore drill | 1 |
| Items and inventory | Item catalog, stock movements, FIFO or weighted average cost per item | 2 |
| Sales | Customers, sales orders, invoices per shipment (PDF, drop-ship lines, editable), payments, deposits, credit notes, refunds, A/R aging, customer statements (page and PDF, from Customers), invoice and statement PDFs laid out like the Zoho originals | 3 |
| Purchasing | Vendors, purchase orders (including drop-ship POs, one PO shared by several sales orders), bills that receive stock at the bill price, vendor payments by check, ACH, or company card, vendor credits and returns, A/P aging, 1099 summary | 4 |
| Banking | Plaid bank feeds or OFX, QFX, and CSV files, an inbox that suggests matches for you to confirm, transfers and loan payments, reconciliation that locks what it clears, check printing on existing voucher stock | 5a |
| Order profitability | Profit per order (sales less stock and drop-ship cost), a report with flags, and a profit panel on each order and direct invoice | After 5a |
| Handling | Twice-monthly bill to the handling company for 55% of each order's profit not yet billed, with a statement PDF, corrections in the next bill, and a month close check | After 5a |
| Migration | Full Zoho history import with month-by-month verification | 5b |

**Not included:** multi-currency, sales tax, multiple warehouses, serial or batch tracking, kits, e-commerce sync, emailing from the app, payroll. See the spec for the full list.

### Items and inventory (Phase 2)

| Task | Where |
|---|---|
| Set up inventory accounts (once, admin) | Settings, Inventory |
| Load items and opening stock from a CSV (admin) | Items, Import CSV. The preview lists every bad row. Nothing saves until all rows are valid |
| Add, edit, and look up items | Items |
| Fix a quantity | Adjustments, New adjustment. Stock can go below zero after you confirm; the cost is estimated until stock is received or counted |
| Count the shelves | Counts. Enter counts without seeing expected quantities, review the differences, then post |
| Check stock value against the books | Reports, Inventory valuation. The difference must be 0.00 |
| Trace one item's receipts to the sales that used them | Reports, FIFO cost lot tracking. Pick the item and dates. Bills with no invoice yet, sales made before stock arrived, and the closing quantity and value (which match Inventory valuation) are flagged |

### Sales (Phase 3)

| Task | Where |
|---|---|
| Set the company name, address, and logo (once, admin) | Settings, Company profile. The logo shows in the sidebar, on the sign-in page, on every PDF, and as the browser tab icon (with no logo, a green D&B mark) |
| Set up sales accounts, default invoice notes, and the next document numbers (once, admin) | Settings, Sales. Set the next numbers to carry on from Zoho's |
| Add a customer | Customers, New customer. Terms default to Net 30. Add or change terms in Settings, Payment terms |
| Add a customer while entering an invoice, sales order, or credit note | + New customer under the Customer box. Name, email, phone, billing address, and terms; the new customer is selected and the lines you typed stay. Add the rest later on the customer's page |
| Take an order, then invoice it a shipment at a time | Sales orders, New sales order, then Invoice a shipment. Lower a quantity or set it to 0 to leave it for later |
| Sell something the manufacturer ships straight to the customer | Mark the line "Drop ship" and name the vendor. No stock moves. It shows on the Drop shipments awaiting bill report until the vendor bill is entered (Phase 4) |
| Fix a saved invoice | Invoices, open it, Edit. The number stays, the books are reposted, and the old version stays under Revisions |
| Print or save an invoice | Invoices, open it, Download PDF |
| Pack a shipment | Invoices, open it, Packing slip. Items and quantities in the box, no prices, with a Received by block. Drop-ship items are listed as shipping separately from their vendor |
| Record a payment | Customers or Payments, Receive payment. Checks and cash wait in Undeposited Funds; ACH and wire go straight to the bank |
| Take checks to the bank | Deposits, New deposit. Tick the payments going in this deposit |
| Give a credit or money back | Credit notes, New credit note, then Apply to an invoice. A refund is admin only, from a payment or credit with an unapplied amount |
| Void a sales document | Admin only, with a reason. Voided documents keep their numbers |
| Send a customer their statement | Customers, Statement. Pick the dates (default last 90 days), check the aging grid and which invoices each payment paid, then Download PDF. The balance equals that customer's row in A/R aging |
| Check A/R against the books | Reports, A/R aging and Undeposited funds. Both show a Difference that must be 0.00 |
| See every invoice with money still owed | Invoices, tick Unpaid only (Overdue only still works) |
| Hand a salesman the collections list | Reports, Unpaid invoices by customer. Every customer's unpaid invoices aged like A/R aging, with unapplied credits and subtotals. Download PDF to print it. The total equals A/R aging and the A/R account |
| Write off an invoice that won't be paid (admin) | Set the Bad debt account in Settings, Sales once. Then open the invoice, Write off. It makes a credit note to Bad debt and applies it. Order profit and handling owed go down by the same amount. To undo it, remove the credit from the invoice, then void the credit note |

### Purchasing (Phase 4)

| Task | Where |
|---|---|
| Set up the accounts payable account, the next document numbers, and the 1099 thresholds (once, admin) | Settings, Purchases. Set the next numbers to carry on from Zoho's |
| Add a vendor, mark 1099 vendors, and enter tax IDs | Vendors, New vendor. Only an admin sees a full tax ID, and only on the edit form |
| Add a vendor while entering a bill, purchase order, or vendor credit | + New vendor under the Vendor box. Name, email, phone, address, terms, and 1099 |
| Track what was ordered | Purchase orders, New purchase order. Nothing is sent to the vendor |
| Receive and bill stock | Open the purchase order, then Bill this order. Stock comes in at the price on the bill. Bill in parts by lowering a quantity, and add freight as an expense line |
| Enter a bill with no purchase order, or an expense bill (rent, utilities) | Bills, New bill. Item lines and expense lines can share a bill |
| Buy something that ships straight to the customer | Open the sales order, then Create drop-ship PO. Billing it posts the cost and clears the invoice from Drop shipments awaiting bill |
| Buy drop-ship lines for several orders on one PO | Sales orders, check the orders, then Create drop-ship PO. One PO per vendor; the same item at the same cost goes on one line, with each order's quantity listed under "For" on the PO and in a ship-to list on its PDF. Bills on that PO are costed to the orders automatically, oldest sales order first, and rebuilt whenever a bill or invoice changes |
| Fix a saved bill | Bills, open it, Edit. The number stays, the books are reposted, and the old version stays under Revisions. Voids are admin only |
| Pay bills | Pay bills. Tick amounts (partial is fine), choose check, ACH, or company card. One payment is made for each vendor, and each check needs its own number |
| Pay a vendor ahead, or without a bill | Pay bills, Single payment. Anything not applied stays as credit with the vendor |
| Send stock back, or get a credit with no return | Vendor credits, Return to vendor or Credit without a return, then Apply to a bill |
| Check A/P against the books | Reports, A/P aging. The Difference must be 0.00 |
| Year-end 1099 totals | Reports, 1099 summary. Check and ACH payments only. Admins can download the CSV for the accountant. Confirm amounts and thresholds with the accountant before filing |
| Enter rent, utilities, and other bills that repeat | Recurring bills, New recurring bill. Expense lines only. Each date's bill is created and posted early that morning (and missed dates catch up when the server starts). Home lists what was created and any schedule that failed. Edits change future bills only |

### Banking (Phase 5a)

Nothing is booked from the bank feed until you confirm it. Confirming a row that matches a document already in the books only links the two.

| Task | Where |
|---|---|
| Add a bank, card, or loan account (once, admin) | Bank accounts, Add account. Pick the ledger account and its kind. Set the next check number for a checking account |
| Hide a closed account | Edit it and mark it inactive. Bank accounts lists only active accounts; tick Show inactive to see the rest |
| Bring in a statement | Bank accounts, Import file. OFX and QFX files read themselves. The first CSV for an account asks which column is which and remembers it. Rows already imported are skipped |
| Bring in transactions automatically (admin) | Bank accounts, Link with Plaid. The bank's own sign-in opens in a pop-up. It syncs four times a day, or press Sync now |
| Look at one account | Bank accounts, click its name. Amount in books and the last balance the bank reported, then Dashboard (30-day balance chart, recent activity), Uncategorized (that account's inbox, every inbox action works here), and All transactions (the register: every posted line with a running balance, filters, CSV and PDF). Also Reports, Bank register, and Chart of accounts, Bank page |
| Work the inbox | Inbox. Confirm a suggestion, Change it to another match or an account, make it a Transfer, or Exclude it with a reason. Tick rows and Confirm ticked rows to do several at once |
| Book the same fee every month | Inbox, Rules. The first active rule that matches the description suggests its account |
| Move money between your accounts, pay the card, pay the loan | Transfers, New transfer, or Transfer on an inbox row. Make it once from either side. The other account's row matches the same transfer and books nothing new |
| Reconcile an account to its statement | Reconcile. Enter the statement date and ending balance (for a card or loan, the amount owed as a positive number), tick what is on the statement, and finish at 0.00 difference. Only an admin can finish or undo it |
| Print a vendor or refund check | Pay by check and leave the number blank, then Checks to print, Print check. Print at 100%, then answer whether it printed correctly. A spoiled number is never used again |
| Fit the printing to your check stock (admin) | Checks to print, open a check, or Bank accounts. Use the layout page: Print calibration page, hold it against a check in front of a light, nudge the offsets, and print it again |

A reconciled month is locked: the documents behind it can't be voided or edited until an admin undoes that reconciliation (the most recent one only).

A month won't close while customer balances, undeposited payments, or vendor balances disagree with the ledger. An admin can close it anyway from Accountant, Month close, with a reason that is saved on the period. Month close also lists, for each ended month that isn't closed, the drop-ship lines invoiced that month that have no vendor bill yet, with a link to Drop shipments awaiting bill. That note never blocks closing; enter the bills first if you want the month's cost of goods sold to be complete.

### Order profitability and handling

Each order's profit is its sales, less credits applied to its invoices, less the cost of what shipped on it (FIFO stock cost plus drop-ship bill cost). An invoice with no sales order is its own order. The handling company is paid 55% of each order's profit, never below zero.

| Task | Where |
|---|---|
| Set up handling (once, admin) | Settings, Handling. Pick the handling vendor and the Handling expense account, set the start date, and confirm the 55% rate. Orders dated before the start date never get handling |
| Change the rate (admin) | Handling settings, Add rate. It applies to orders dated on or after its date |
| See the profit of every order | Reports, Order profitability. Filter by date, customer, or "Has unbilled handling". Flags show a drop-ship line whose bill isn't entered, an order below zero, and orders before the start date |
| See one order's profit | Open the sales order or direct invoice. The profit panel shows sales by invoice, credits, cost by line, and each handling bill that billed it |
| Bill handling, on the 15th and the last day of the month | Handling, Next. Check the preview, then Create bill. The bill carries each order's handling to date less what earlier bills carried, so a late drop-ship bill, a credit, or an edit is corrected in the next bill. If corrections exceed new handling, it creates a vendor credit instead |
| Pay the handling company | Pay bills, like any other bill |
| Undo the latest handling bill (admin) | Handling, open the run, Void. Only the latest run can be voided, and only before it is paid. Handling bills can't be voided or edited from Bills |

A month won't close until both of its handling bills are created. An admin can close it anyway with a reason.

### Everyday screens

| Task | Where |
|---|---|
| Add a user, change a role, reset a password, or block sign-in (admin) | Settings, Users and roles |
| Look up any journal entry, or follow it back to its invoice, bill, or payment | Accountant, Journal entries |
| Post a manual adjustment | Accountant, Journal entries, New journal entry. Debits must equal credits |
| Post the same entry every month (depreciation, accruals) | Accountant, Recurring journal entries. Works like recurring bills |
| Run a report for a common period | Pick a Period (Today, This week, This month, Last month, This quarter, Last quarter, This year, Year to date, Last year) and it runs. As-of reports offer Today and the end of last month, quarter, or year. A bookmarked period always means that period as of the day it is opened |
| Sort or change the columns of a list | Click a column heading to sort the whole list (click again to reverse). Columns, top right, adds or hides columns. Each user keeps their own columns and last sort. Lists with dates also have a Period filter |
| Keep the vendor's PDF, a receipt, or a W-9 with a record | Open the invoice, bill, order, payment, credit, journal entry, customer, or vendor, then Attachments, Add file. PDF, PNG, or JPEG up to 10 MB. Only an admin can remove a file, with a reason; the file is kept and listed under Removed files. Files are in the backups |
| Attach a photo from your phone through Claude | Bill and payment previews from Claude include an upload link, and `attach_file` gives one for any existing document. Open it, pick the photo or PDF, then confirm in Claude. Files show "From Claude". Needs `DNB_APP_URL` (see Use DNB Books from Claude) |
| Void a journal entry (admin) | Open the entry, Void |
| Add or rename an account, or mark it inactive | Accountant, Chart of accounts |
| Close or reopen a month (admin) | Accountant, Month close |
| Run a report | Reports. The list stays on the left while the report shows on the right |
| Compare with earlier years | Profit and loss, Balance sheet, Trial balance, or Order profitability, then Compare with. Up to 3 prior years, with change and % change |
| Save or print a report | Open the report, Download PDF. Every report has it |
| Cash-basis profit and loss | Reports, Profit and loss, Basis: Cash. Income counts when customers pay and bill expenses when bills are paid, split across each document's lines; cost of goods sold, stock adjustments, and journal entries count when posted |
| See sales and purchases by customer, vendor, or item | Reports, Sales and purchases. Each ends with a check against the ledger that must be 0.00 |
| Cash flow statement | Reports, Cash flow statement. Indirect method: net income, then changes by operating, investing, and financing. Depreciation is added back in operating. The check against bank balances must be 0.00 |
| Number new items automatically | Settings, Inventory, SKU series. Set the base SKU, the next number, and the digits. New items get the next SKU filled in; saving one in the series moves the counter past it |
| Know what to reorder | Set a Reorder point on each stock item, then Reports, Low stock (also a tile on Home). On order counts open purchase orders, not drop ships |
| Send a purchase order | Open the purchase order, Download PDF, attach it to your email |
| See who changed what | Settings, Audit log (admin only). Filter by record, type, user, action, and dates |
| See where cash is heading | Banking, Cash forecast (also under Reports). Daily for 30 days, weekly for 13 weeks, or monthly for 12 months. Open invoices are placed when each customer usually pays (their average over the last year); open bills, and bills that recurring schedules will create, on their due dates. Payroll and other costs count only once they're entered as bills |
| Cash flow and income at a glance | Home. Charts for the last 12 months; hover a month for its numbers, or Show as table |
| Use DNB Books from Claude (admin turns it on per person) | Settings, Claude connections. See [Use DNB Books from Claude](#use-dnb-books-from-claude) |
| Compare a month with Zoho during the parallel run (admin) | Accountant, Parallel month check, New check. Pick the month, upload Zoho's backup zip (Zoho: Settings, Backup your data) and its Trial Balance, Profit and Loss, A/R and A/P Aging Summary, Inventory Summary, and Inventory Valuation Summary CSVs. Documents are paired by customer or vendor, date, and amount (bills also by the vendor's invoice number), since the two systems number them differently. Every document that doesn't pair exactly and every report line that differs is listed. The files aren't kept; the result is, with a PDF |
| See how close you are to canceling Zoho (admin) | Accountant, Cutover. The four checks below, worked out from the import, the parallel month checks, Month close, and the restore drills, plus the catch-up steps to tick off |
| Raw database screens (rarely needed, admin) | Settings, Advanced |

## How it works

```
   Linux server (Docker)                                Office computers
  ┌────────────────────── docker compose ──────────────┐   ┌──────────────┐
  │  app        DNB Books (Python / Django) on :8000   │◄──│  web browser │
  │  scheduler  nightly backup, restore drill, bank sync│  └──────────────┘
  │  mcp        Claude connector on :8001 (via tunnel) │◄── Claude, through Cloudflare Access
  │  ./data     database (one SQLite file), backups    │
  └──────────────────────┬─────────────────────────────┘
                         │ nightly encrypted copy (rclone)
                         ▼
                 Google Drive (dnb-backups folder)
```

Rules the system enforces:

- Every entry balances (debits equal credits), or it is not saved.
- Amounts are exact to the cent. No floating point.
- Posted entries cannot be edited. Mistakes are fixed by voiding, which creates a reversing entry and keeps the original on record.
- Closed months are locked. Only an admin can reopen one, and must give a reason.
- Reports read only from the ledger, so they always agree with each other.
- Every change records who made it and when.

## Getting started

### First-time install (on the server)

You need Docker with the Compose plugin, and git.

1. Get the code: `git clone <repository URL> dnb-books && cd dnb-books`
2. Copy `.env.example` to `.env` and fill in:
   - `DNB_SECRET_KEY`: any long random text (for example the output of `openssl rand -hex 32`).
   - `DNB_ALLOWED_HOSTS`: the server's name and IP address as people will type them, plus `localhost`.
   - Reaching it through a Cloudflare Tunnel (for example `books.example.com`): add that name to `DNB_ALLOWED_HOSTS`, set `DNB_CSRF_TRUSTED_ORIGINS=https://books.example.com`, and don't override the Host header on the tunnel rule. Without the trusted origin, every form there, including the sign-in, is refused.
   - `DNB_TIME_ZONE`: your time zone, for example `America/Los_Angeles`. Backup times use it.
3. Build and start: `docker compose up -d --build`. The first start creates the database in `./data`.
4. Create the backup key and the first admin user:

```bash
docker compose exec -u dnb app python manage.py generate_backup_key
docker compose exec -u dnb app python manage.py createsuperuser
```

   Put the printed key in `.env` as `DNB_BACKUP_KEY`, save a copy in your password manager, then `docker compose up -d` so the app reads it.
5. Connect Google Drive for off-site backups (next section).
6. Open `http://<server>:8000` and log in.

Always run commands inside the container with `-u dnb`, as shown, so files in `./data` stay owned by the app.

### Connect Google Drive (once)

Backups are encrypted, then copied to Google Drive with [rclone](https://rclone.org/drive/).

1. On the server, start rclone's setup: `docker compose run --rm app rclone config`
2. Choose `n` (new remote), name it `gdrive`, storage type `drive`. Leave client id and secret blank, choose scope `1` (full access), and leave the rest at their defaults.
3. When it asks "Use web browser to automatically authenticate?", answer `n`. The server has no browser, so rclone prints a command like `rclone authorize "drive" "..."`.
4. On any computer with a browser, [install rclone](https://rclone.org/install/), run that exact command, sign in to the Google account that should hold the backups, and paste the token it prints back into the server prompt.
5. Finish the prompts, then set `DNB_BACKUP_REMOTE=gdrive:dnb-backups` in `.env` and run `docker compose up -d`.
6. Test it: `docker compose exec -u dnb app python manage.py backup_now`, then check that the file appears in the `dnb-backups` folder in Google Drive, and run `docker compose exec -u dnb app python manage.py restore_drill`.

### Banking setup (Phase 5a)

Do these once after `./update.sh`.

1. **Make the key that protects bank sign-ins.** Run `docker compose exec -u dnb app python manage.py generate_field_key`, put the printed key in `.env` as `DNB_FIELD_KEY`, and save a copy in your password manager. Without it, linked banks can't sync and have to be linked again. Then `docker compose up -d`.
2. **Plaid keys (optional).** From your Plaid developer account, put `PLAID_CLIENT_ID` and `PLAID_SECRET` in `.env`, and `PLAID_ENV=sandbox` or `production`. Production needs Plaid's approval for live banks. Without keys, the Link button is hidden and file import still works. Sync times default to 06:00, 10:00, 14:00, and 18:00 (`DNB_BANK_SYNC_TIMES`).
3. **Try Plaid safely (with Sandbox keys only).** `docker compose exec -u dnb app python manage.py plaid_sandbox_check` links Plaid's test bank, syncs it, and prints the counts. It refuses to run against production.
4. **Add the bank accounts** under Banking, Bank accounts, then link or import. Set each checking account's next check number.
5. **Calibrate the check printing.** Open the layout page for the account, print the calibration page at 100% on plain paper, hold it against a voucher check in front of a light, and nudge the offsets until the boxes sit on the lines. Then print one real check on plain paper held against the stock before using the stock.

### Use DNB Books from Claude

The `mcp` service lets people use DNB Books from Claude on the web, desktop, or phone. Claude can look things up and run 29 reports (including sales and purchases by customer, vendor, and item, and the cash flow statement), list recurring schedules, and can create invoices, sales orders, customer payments, credit notes, refunds, deposits, bills, vendor payments, vendor credits, purchase orders, bank transfers, stock and value adjustments, drop-ship purchase orders, journal entries, recurring bills and journal entries (and pause or resume them), customers, vendors, and items. Admins can write off an invoice as bad debt. Bill and payment previews include a one-time upload link (60 minutes) for attaching the bill or receipt from your phone; files uploaded before you confirm are held and attached when you do. Every change comes back as a preview first; nothing is saved until the person confirms it, once, within 15 minutes. Admins can also void documents and edit invoices, bills, and orders. For those, the person must type the document number back to confirm, a reason is required, and voids post a reversing entry. Closing and reopening a month, the bank inbox, reconciliation, check printing, imports, and settings stay in the app. Claude can read what blocks a month close. Each person works with their own role, and every change shows in the audit log under their name. A document is voided with its own void tool, not through its journal entry or stock movement.

Sign-in is done by Cloudflare Access, not by DNB Books. The service refuses any request without a valid Access token for its application, and the token's email must match a DNB Books user with Claude access turned on.

Do these once:

1. **Tunnel.** On the `LopezHome` tunnel, add the public hostname `mcp.lopezhome.casa` pointing to `http://192.168.0.33:8001`. No Host header override.
2. **Access application.** Add a self-hosted Access application for `mcp.lopezhome.casa` with the "Owner only" policy, and turn on **Managed OAuth** (Advanced settings). It must take precedence over the wildcard application. Copy its **Application Audience (AUD) tag**.
3. **`.env` on the server.** Set `DNB_CF_ACCESS_TEAM_DOMAIN` (your team, like `yourteam.cloudflareaccess.com`), `DNB_CF_ACCESS_AUD` (the tag from step 2), `DNB_MCP_ALLOWED_HOSTS=mcp.lopezhome.casa`, and `DNB_APP_URL=https://books.lopezhome.casa` (for upload links; anyone else who will use them must be allowed by the Access policy for that hostname). Then `docker compose up -d --build`.
4. **DNB Books.** Make sure your user has the same email as your Cloudflare login (Settings, Users and roles), then turn on Claude access for yourself in Settings, Claude connections.
5. **Claude.** Add a custom connector with the URL `https://mcp.lopezhome.casa/mcp` and sign in through Cloudflare when asked.

To stop everything at once, use Turn off Claude access in Settings, Claude connections. To sign everyone out, revoke sessions in Cloudflare Access. Check `docker compose logs mcp` if a connection fails.

### Import from Zoho (Phase 5b, once)

The import replays the whole Zoho history into a new, empty database. It never writes to the live database file directly: it copies the database to `dnb.sqlite3.import-copy`, imports into the copy, and compares the result with Zoho's own reports (the tie-out). A real run replaces the database with the copy only when the tie-out passes, and only after a backup. If anything goes wrong, the copy is deleted and the database is left as it was. Expect it to take tens of minutes.

1. Put the Zoho export zip in `./data/zoho/` (for example `./data/zoho/export.zip`) and Zoho's reports in `./data/zoho/reports/`: `trial_balance.csv`, `pl_2020.csv` to `pl_2026.csv`, `ar_aging.csv`, `ap_aging.csv`, `inventory_summary.csv`, and `inventory_valuation.csv`. Optional: `opening_balances.csv` and `deposit_pairs.csv`.
2. Stop the app and the scheduler, so nothing writes to the database while it is swapped:

```bash
docker compose stop app scheduler
```

3. Dry run. It prints progress per month (`2021-03: 412 events`), writes `report.html` and `report.pdf` next to the export, and keeps nothing else. It exits 0 when the tie-out passes and 1 when it doesn't.

```bash
docker compose run --rm app python manage.py import_zoho /data/zoho/export.zip --reports /data/zoho/reports --user <admin username> --dry-run
```

   Add `--opening-balances /data/zoho/opening_balances.csv` and `--deposit-pairs /data/zoho/deposit_pairs.csv` when you have them. A transfer out of Undeposited Funds with no exact set of payments stops the run; list its payments in `deposit_pairs.csv` (`date,amount,payment_numbers`, numbers separated by `;`) and run again.
4. Read the report. When it is clean, run the same command without `--dry-run`. It backs up the database, swaps in the import, and prints `Imported. Restart the app.` To import even though some differences remain, add `--accept-differences`.
5. Start the app again: `docker compose up -d`.

The command refuses a database that already has documents, and lists every problem in the export (one per line) before anything is imported.

### Old payments Zoho never deposited

Zoho cleared years of customer payments out of Undeposited Funds with one manual journal ("Move Undeposited to Bank", bank in, Undeposited Funds out) instead of deposits. The import now recognizes that journal when its amount equals every earlier undeposited payment, and links those payments to it (`deposit_pairs.csv` rows can also name the payments behind any other entry, such as a vendor payment paid from Undeposited Funds). Nothing is posted: the existing entry is the proof, and the payments stop showing on New deposit and the Undeposited funds report.

A database that was already imported is repaired with `repair_undeposited`. It is a dry run unless you add `--apply`, takes a backup first, links only when every total matches to the cent, changes nothing otherwise, and is safe to run twice:

```bash
docker compose exec -u dnb app python manage.py repair_undeposited
docker compose exec -u dnb app python manage.py repair_undeposited --apply
```

Payments it cannot explain are listed with the unlinked entries that took money out of Undeposited Funds. Put each pair in a file (`entry,payment_numbers`, for example `JE-112345,PMT-04321`) and add `--pairs <file>`. If the clearing entry also paid out money that a journal had put into Undeposited Funds, name that journal in a third column, `other_entries` (`;`-separated): payments plus those debits must equal the entry's Undeposited Funds credit to the cent. If either entry is voided, the payments are waiting again.

### Catch-up after the import

The Zoho export ends before the cutover, so bring the books up to today in this order. Everything here is done in the app.

1. Back up (`docker compose exec -u dnb app python manage.py backup_now`). Run the import as a dry run, read the tie-out, and run it for real when it is clean (see [Import from Zoho](#import-from-zoho-phase-5b-once)).
2. Enter the purchase bills missing from February 2026 onward (Purchasing, Bills).
3. Enter sales after August 20, 2026 (Sales, Invoices).
4. Finish the Dec 31, 2025 reconciliation for each bank and card account. The import leaves each one in progress with every line ticked: open Banking, Reconcile, type the statement balance, and finish when the difference is 0.00.
5. Link the banks with Plaid, or import statement files. Set each account's Feed starts date on its Bank accounts page if it isn't Jan 1, 2026. Rows dated before it arrive excluded, with the reason, and can be restored.
6. Work the inbox oldest first: Pay bills (for money out) and Receive payment (for money in) on rows that settle bills and invoices, transfers and card payoffs, and expenses by rule.
7. Reconcile each month of 2026.
8. Set up handling (Cordon as the payee, a new Handling expense account, start date = go-live, 55%). Bill the listed unbilled orders by hand.
9. Count stock and enter the count.
10. Run the parallel month: enter everything in both systems, close the month in both, then run Accountant, Parallel month check with Zoho's backup and reports for that month. Fix what it lists and run it again until it passes.
11. Cancel Zoho once Accountant, Cutover says "Ready to cancel Zoho." Tick each step there as it is done.

### Everyday use

| Task | How |
|---|---|
| Open the app | `http://<server>:8000` |
| Update the app | `./update.sh`: backs up, pulls the new version, rebuilds, and restarts. Database changes apply on start. |
| Back up now | Home screen, Backups card, **Back up now** (admins). Or `docker compose exec -u dnb app python manage.py backup_now`, which prints each step. |
| Check backups work | `docker compose exec -u dnb app python manage.py restore_drill` |
| See what the scheduler did | `docker compose logs scheduler` |
| See what the Claude service did | Settings, Claude connections (call log), or `docker compose logs mcp` |
| Stop / start | `docker compose down` / `docker compose up -d` |

### Backups

The `scheduler` service runs `backup_now` every day at 1:15 AM, `restore_drill` on the 1st of each month at 2:15 AM, `sync_banks` at the times in `DNB_BANK_SYNC_TIMES`, `run_recurring` (recurring bills and journal entries) every day at 5:00 AM and once when it starts, and `clean_uploads` at 3:30 AM (deletes files uploaded through Claude links for previews that were never confirmed) (server time zone; change with `DNB_BACKUP_TIME`, `DNB_DRILL_TIME`, and `DNB_RECURRING_TIME`). Each backup is one encrypted file, `dnb-YYYYMMDD-HHMMSS.tar.enc`, holding the database and the uploaded files (the company logo, attachments, and the reconciliation, handling, and migration report PDFs). It is written to `./data/backups` and copied to Google Drive. The app keeps the last 30 days plus the newest backup of every month, in both places. The restore drill downloads the backup from Google Drive, so it proves the off-site copy works; it checks the database in the backup. Backups made before this change are named `.sqlite3.enc` and hold the database only; they restore the same way, but have no uploaded files. Retention treats both names alike.

If a backup or upload fails, the home screen shows a red warning, for example "Backup saved locally but not uploaded: …".

**Back up now and progress.** Admins can start a backup from the Backups card on the home screen. The `scheduler` service picks it up within 5 seconds and runs it the same way as the nightly backup, so the scheduler must be running (`docker compose ps`). While it runs, everyone sees a progress bar with the step (Checking settings, Copying the database, Packing uploaded files, Encrypting, Uploading the off-site copy, Removing old backups). During the upload it shows MB sent, speed, time left, and how many times Google asked rclone to slow down. Afterward the card shows how long the backup took and its slowest step, or the step a failed backup stopped in. Only one backup runs at a time. A backup with no progress for 20 minutes, or a request the scheduler hasn't started in 10, is marked failed so it doesn't block the next one.

**Slow uploads ("rclone took longer than 15 minutes").** The database copy, packing, and encryption finish first and the backup is saved in `./data/backups`. Only the Google Drive upload has the 15-minute limit. If the progress shows Google asking rclone to slow down many times, the cause is most likely rclone's built-in Google sign-in, which is shared by every rclone user and rate-limited by Google. The fix is a private Google client ID: follow [Making your own client_id](https://rclone.org/drive/#making-your-own-client-id), then run `docker compose run --rm app rclone config`, edit the `gdrive` remote, enter the new client ID and secret, and sign in again as in [Connect Google Drive](#connect-google-drive-once). Then press Back up now to check the upload speed.

**Restore**

```bash
# 1. Copy the backup down from Google Drive (skip if it is still in ./data/backups)
docker compose run --rm app rclone copy gdrive:dnb-backups/<backup file> /data/backups/
# 2. Decrypt it to a new database file and a new folder of uploaded files (never overwrites)
docker compose run --rm app python manage.py restore_backup /data/backups/<backup file> --to /data/restored.sqlite3 --media-to /data/restored-media
# 3. Swap them in
docker compose down
mv data/dnb.sqlite3 data/dnb-before-restore.sqlite3 && rm -f data/dnb.sqlite3-wal data/dnb.sqlite3-shm
mv data/restored.sqlite3 data/dnb.sqlite3
mv data/media data/media-before-restore
mv data/restored-media data/media
docker compose up -d
```

For an old `.sqlite3.enc` backup, use the same commands. It has no uploaded files, so the `--media-to` folder is not created: skip the two `media` lines in step 3 and keep the current `data/media` folder. (If `data/media` does not exist yet, skip the first of those two lines for a new backup too.) The command prints a reminder of these steps when it finishes. The restore refuses unsafe archives (names that point outside the restore folder, links) and stops without writing anything.

**Important:** backups are encrypted. Keep a copy of the backup key (`DNB_BACKUP_KEY` in `.env`) in a password manager. Without it, backups cannot be restored. The rclone sign-in lives in `./data/rclone/rclone.conf`; treat it like a password.

**Network:** the app serves plain HTTP and is meant for the office network only. Do not expose port 8000 to the internet without putting a reverse proxy with HTTPS in front of it.

### Sign-in and security

- **Failed sign-ins.** After 5 wrong passwords for one username within 15 minutes, or 30 from one address, sign-in is refused for 15 minutes ("Too many failed sign-ins. Try again in 15 minutes."), even with the right password. It applies to the app's sign-in and the admin's. To let someone in sooner, an admin deletes their rows under Admin, Sign-in failures.
- **Forgotten passwords.** There is no email reset. An admin sets a new password under Admin, Users. Signed-in users change their own at `/accounts/password_change/`.
- **HTTPS through the tunnel.** Requests through the Cloudflare tunnel count as HTTPS: the sign-in cookies are marked Secure there and the browser is told to always use HTTPS for that address (HSTS, one year). Plain HTTP on the office network works as before. If the tunnel's hostname ever has to serve plain HTTP, remove `SECURE_HSTS_SECONDS` first and wait out the year, or use a new hostname.
- `manage.py check --deploy` lists five warnings (W005, W008, W012, W016, W021). They are on purpose: no subdomain or preload HSTS, no HTTPS redirect (the office network has no certificate), and cookies secured per request instead of always.

## Roadmap

```
 P1 Ledger core ─► P2 Items+Inventory ─► P3 Sales ─► P4 Purchasing ─► P5a Banking+Checks ─► P5b Zoho migration ─► Parallel month ─► Cancel Zoho
```

Zoho is canceled only after all of these pass:

1. Every month of imported history matches Zoho's trial balance to the cent.
2. Customer and vendor balances and stock on hand match Zoho at cutover.
3. One real month-end close gives identical results in both systems.
4. A backup restore drill succeeds.

## Documentation

- Design spec: [`docs/superpowers/specs/2026-10-27-zoho-replacement-design.md`](docs/superpowers/specs/2026-10-27-zoho-replacement-design.md)
- Phase plans: [`docs/superpowers/plans/`](docs/superpowers/plans/)
- Phase specs: [`docs/superpowers/specs/`](docs/superpowers/specs/)
- Staff manual: built by `scripts/build_manual.sh` (see [Staff manual](#staff-manual))
- Instructions for Claude Code sessions: [`CLAUDE.md`](CLAUDE.md)

## Development

```bash
uv sync            # install dependencies
uv run pytest -q   # run tests
./start.sh         # run the app outside Docker (uses .env)
```

Each phase gets its own spec and plan before any code is written. Work happens on `claude/*` branches and lands through pull requests into `main`.

Chrome and Edge fetch a page while its link is hovered (speculation rules in `core/templates/core/base.html`), so a plain link must never change data. Use a form that posts, or mark the link `data-no-prefetch`. `tests/test_speed.py` opens every reachable link and fails on any database write. Static files are cached for a year because their URLs carry a content hash; a changed font file needs a new name.

`tests/test_books_stress.py` runs random mixes of sales, purchasing, drop-ship, stock, journal entry, and month close work across two months, and checks after each step that the books still tie out (A/R, A/P, stock, trial balance, balance sheet, inventory value), then that every report's own check reads zero. It takes about a minute and a half. Run it with `uv run pytest tests/test_books_stress.py -q --hypothesis-show-statistics` to see which operations ran. The test database is one file (`data/test.sqlite3`), so don't run two pytest commands at once.

### Taking screenshots
Screens are checked visually against `docs/design/items-mockup.html`. Use a throwaway database, never `data/`:

```bash
export DNB_DB_PATH=/tmp/demo.sqlite3 DNB_DEBUG=1
uv run python manage.py migrate
uv run python manage.py seed_demo          # user demo / demo-pass-123, with items, customers, invoices, and payments; refuses a non-empty database
uv run python manage.py runserver 8765 --noreload &
node scripts/screenshots.mjs http://127.0.0.1:8765 /tmp/shots / /reports/trial-balance/
```

This saves `<name>-light.png` and `<name>-dark.png` (full page) for each path. It uses the Playwright that is pre-installed in cloud sessions and is not an app dependency.

### Staff manual
"Using DNB Books" is a manual for the people who enter the work: sign in, sales, purchases, stock, banking, reports, month end, attachments and Claude, and admin. Each task has numbered steps and a screenshot. The text is `core/templates/manual/manual.html`; the screenshots are never committed. Rebuild it after a screen changes:

```bash
scripts/build_manual.sh   # writes build/manual/manual.html and build/manual/manual.pdf
```

The script makes a throwaway `seed_demo` database, serves it on port 8791 (set `MANUAL_PORT` to change it), saves each screen with `scripts/manual_shots.mjs`, and runs `manage.py build_manual`. The HTML file holds its screenshots and has an Auto, Light, and Dark toggle; the PDF is the same pages for printing. The build stops and names any screenshot the text uses that wasn't captured. Like the screenshot script, it needs the Playwright that cloud sessions have, so run it in a Claude Code session, not on the server. When you add a `{% shot "name" "caption" %}` to the text, add the same name to the list in `scripts/manual_shots.mjs`.
