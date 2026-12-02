# Quick periods on reports and lists, sortable columns, and column choices: design

Status: the owner asked for this on 2026-12-01 to match Zoho. Decisions taken in chat with AskUserQuestion:
- Fiscal year is January to December. No new setting.
- Lists with a date column also get the Period filter.
- Column choices are saved per user in the database, so they follow the user to any device.
- Sorting and column choices go on list screens in this batch. Table reports keep fixed columns for now.

## 1. Quick periods

### 1.1 Range presets
A "Period" dropdown in front of From and To. Dates are counted from today (the server's local date).

| Value | Label | From | To |
|---|---|---|---|
| `today` | Today | today | today |
| `yesterday` | Yesterday | today - 1 | today - 1 |
| `this_week` | This week | Sunday of this week | Saturday of this week |
| `last_week` | Last week | Sunday of last week | Saturday of last week |
| `this_month` | This month | 1st of this month | last day of this month |
| `last_month` | Last month | 1st of last month | last day of last month |
| `this_quarter` | This quarter | 1st day of this quarter | last day of this quarter |
| `last_quarter` | Last quarter | 1st day of last quarter | last day of last quarter |
| `this_year` | This year | Jan 1 | Dec 31 |
| `year_to_date` | Year to date | Jan 1 | today |
| `last_year` | Last year | Jan 1 of last year | Dec 31 of last year |
| `custom` | Custom | the From and To typed | |

Quarters are Jan to Mar, Apr to Jun, Jul to Sep, Oct to Dec. Weeks run Sunday to Saturday.

### 1.2 As-of presets
Reports with a single "As of" date (balance sheet, aging, open invoices, balances, inventory valuation) get a Period dropdown with: Today, End of last month, End of last quarter, End of last year, Custom.

### 1.3 Behavior
- Choosing a preset fills From and To (or As of) and runs the report or list at once.
- Typing in a date switches the dropdown to Custom.
- The preset is in the URL (`period=last_month`). A bookmarked or shared link to "Last month" always means last month as of the day it is opened. The server works the dates out again; the dates in the URL are ignored for any value but `custom`.
- When a report opens with its default dates, the dropdown shows the preset those dates match (for example the P&L default, Jan 1 to today, shows "Year to date"). Dates that match no preset show Custom.
- An unknown `period` value is treated as Custom.
- Without JavaScript the dropdown still works: pick it and press Run.

### 1.4 Where
- Every report that has From and To: P&L, general ledger, sales by customer and by item, purchases by vendor and by item, cash flow, customer statement, stock movements, FIFO lots, order profitability, bank register.
- Every report with As of: balance sheet, trial balance, A/R and A/P aging, unpaid invoices, open invoices, customer and vendor balances, inventory valuation. Bills due is excluded: its "Due through" date is not a period.
- Lists in section 2 that have a date column. On lists the first choice is "All dates", the default, which applies no date filter. The filter reads the document date (the Date column).

## 2. List screens: sort and columns

### 2.1 Lists in this batch

| List | Period filter | Columns shown by default | Columns that can be added |
|---|---|---|---|
| Invoices | yes | Invoice, Customer, Date, Due, Total, Balance, Status | Sales order, Terms, Amount paid, Days overdue, Created by |
| Sales orders | yes | Order, Customer, Date, Status, Units left to invoice | Expected delivery, Total, Created by |
| Customer payments | yes | Payment, Customer, Date, Method, Amount, Unapplied, Status | Reference, Deposit, Created by |
| Credit notes | yes | Credit note, Customer, Date, Reason, Total, Unapplied | Write-off of, Created by |
| Deposits | yes | Deposit, Date, Bank account, Payments, Total, Status | Created by |
| Bills | yes | Bill, Vendor, Vendor invoice, Date, Due, Total, Balance, Status | Purchase order, Terms, Amount paid, Days overdue, Created by |
| Purchase orders | yes | Order, Vendor, Date, Expected, Status, Total, Units left to bill | Created by |
| Vendor payments | yes | Payment, Vendor, Date, Method, Paid from, Amount, Unapplied, Status | Check number, Reference, Created by |
| Vendor credits | yes | Credit, Vendor, Date, Kind, Total, Unapplied, Status | Reason, Created by |
| Customers | no | Customer, Contact, Terms, Balance, Status | Email, Phone, Resale certificate |
| Vendors | no | Vendor, Contact, Terms, 1099, Balance, Status | Email, Phone, Default expense account |
| Items | no | SKU, Name, Category, Type, On hand, Unit cost, Value | Sale price, Purchase cost, Unit, Vendor part number, Reorder point |
| Journal entries | yes (has From and To today) | Date, Entry, Reference, Memo, Source, Status, Amount | Created by, Posted by |
| Inventory adjustments | yes | Date, SKU, Kind, Quantity, Value, Reason, Entry, User | Item name |
| Transfers | yes | Transfer, Date, Kind, From, To, Amount, Principal, Interest | Created by |

The default columns are the columns each list shows today, so nothing changes for a user who never opens the picker. Where today's list has an unlabeled tag column, it gets the label "Status".

Not in this batch: the bank inbox (a work queue with its own actions), the bank register's sorting (its running balance only makes sense in date order; it gets the Period filter), bank rules and bank accounts, stock counts, recurring schedules, and handling runs (short, unpaginated lists). The selection checkboxes on sales orders and the Void links on adjustments and transfers are not columns; they always show.

### 2.2 Sorting
- Click a column heading to sort the whole list by it, across every page, not just the rows on screen. Click it again to reverse. An arrow (▲ ascending, ▼ descending) marks the sorted column.
- First click sorts ascending: A to Z, oldest first, smallest first.
- Ties are broken by the record's number, newest first.
- Changing the sort goes back to page 1. Search, filters, and period are kept.
- Each list remembers the user's last sort, saved with the column choices. Each list's default sort is its current order (newest first for documents, by name for contacts, by SKU for items).
- Totals, balances, and unapplied amounts sort by a database sum. The amounts shown are still the exact amounts from the existing balance math.
- Not sortable (heading is plain text): Units left to invoice, Units left to bill, Days overdue (sort by Due instead), the Status tag column on invoices and bills, and Unit cost on items (it is worked out from every stock movement).
- Balance, Amount paid, and Unapplied sort a void document as 0 (blank for Amount paid), the way the screen shows it.
- Customer and vendor Balance, and item On hand and Value, sort over the values the page already works out for every row. Non-stock items sort after stock items.
- An unknown or hidden sort column falls back to the list's default sort.

### 2.3 Column picker
- A "Columns" button at the top right of each list opens a panel with a checkbox for every column, in the list's order.
- The identifying column (the document number, name, or SKU; Entry on journal entries; SKU on adjustments) is always shown. Its box is checked and disabled.
- Save applies the choice and returns to the same list, with the same filters and page. "Reset to default" goes back to the default columns and sort.
- Saved per user, per list, in the database. Another user's choice never changes yours.
- A column key that no longer exists is ignored, so a later change to a list can't break a saved choice.
- Column order is fixed. Reordering columns is not in this batch.
- List cells stay on one line (journal Memo and Reference wrap). A table wider than the screen scrolls sideways inside its card; the page itself never scrolls sideways.

### 2.4 Messages
- Picker with nothing changed and saved: no message, just return.
- Picker saved: "Columns saved."
- Reset: "Columns reset to default."

## 3. Data
`core.ListPreference`: user (FK), list_key (short string, for example "invoices"), columns (JSON list of keys), sort (string, for example "-date"), updated_at. Unique on (user, list_key). Deleting a user deletes their preferences. Not audited (a display choice, not a record).

## 4. Out of scope
Column choices and sorting on table reports, reordering columns, saved custom views with a name, list CSV export, a fiscal year setting.
