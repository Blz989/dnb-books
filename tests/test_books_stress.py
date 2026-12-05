"""Cross-module stress test: random sales, purchasing, drop-ship, stock, and ledger operations, in random date
order, across two months and a month close. After every operation the books must still tie out; at the end every
report's own check must read zero and every month must be closable."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from hypothesis import HealthCheck, event, example, given, settings as hyp_settings, strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase

from contacts.models import Customer, Vendor
from core.roles import ADMIN_GROUP
from handling import profit as handling_profit
from handling.models import HandlingSettings
from handling.rates import add_rate
from items.errors import StockError
from items.models import CostingMethod, InventorySettings, Item, ItemType, MovementKind, StockMovement
from items.reports import inventory_valuation
from items.stock import StockLine, check_invariants, record_movements, record_value_adjustment, void_movement
from ledger.cash_flow import cash_flow
from ledger.errors import PostingError
from ledger.models import Account, AccountSubtype, AccountType, EntryStatus, JournalEntry
from ledger.periods import close_period, close_problems, reopen_period
from ledger.posting import LineSpec, post_entry, void_entry
from ledger.reports import balance_sheet, profit_and_loss, trial_balance
from ledger.sales_reports import purchases_by_item, purchases_by_vendor, sales_by_customer, sales_by_item
from purchasing import checks as purchasing_checks
from purchasing import dropship
from purchasing.balances import bill_balance, vendor_credit_unapplied
from purchasing.errors import PurchasingError
from purchasing.models import (
    Bill, DropShipAllocation, PurchaseOrder, PurchasingSettings, VendorCredit, VendorPayment,
    VendorPaymentMethod as VM,
)
from purchasing.posting.bills import (
    BillAdjustmentSpec, BillExpenseSpec, BillItemSpec, bill_from_po, create_bill, edit_bill, void_bill,
)
from purchasing.posting.credits import (
    AllowanceLineSpec, ReturnLineSpec, apply_vendor_credit, create_allowance_credit, create_return_credit,
    void_vendor_credit,
)
from purchasing.posting.orders import POLineSpec, create_drop_ship_pos, create_po, po_remaining
from purchasing.posting.payments import pay_vendor, void_vendor_payment
from purchasing.reports import ap_aging
from sales import checks as sales_checks
from sales.balances import credit_unapplied, invoice_balance, payment_unapplied
from sales.errors import SalesError
from sales.models import (
    CreditNote, Deposit, DocStatus, Fulfillment, Invoice, InvoiceLine, Payment, PaymentApplication,
    PaymentMethod, Refund, RefundMethod, SalesOrder, SalesSettings,
)
from sales.posting.deposits import make_deposit, undeposited_payments, void_deposit
from sales.posting.invoices import InvoiceLineSpec, create_invoice, edit_invoice, invoice_from_order, void_invoice
from sales.posting.orders import OrderLineSpec, create_order
from sales.posting.receipts import (
    CreditLineSpec, apply_credit, apply_payment, create_credit_note, issue_refund, oldest_first, receive_payment,
    remove_application, void_credit_note, void_payment, void_refund,
)
from sales.posting.writeoff import write_off
from sales.reports import ar_aging

D = Decimal
ZERO = D("0.00")
START, END = date(2026, 10, 1), date(2026, 11, 30)
FAR = date(2027, 12, 31)
MONTHS = ((2026, 10), (2026, 11))
REFUSED = (SalesError, PurchasingError, PostingError, StockError, PermissionDenied, ValueError)


def day(month, n):
    return date(2026, month, n)


class BooksHoldTogetherUnderRandomOperations(HypothesisTestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.user = get_user_model().objects.create_user("stress", password="pw")
        self.user.groups.add(Group.objects.get(name=ADMIN_GROUP))

        def acct(n, name, t, s):
            return Account.objects.create(number=n, name=name, type=t, subtype=s)

        A, S = AccountType, AccountSubtype
        self.bank = acct("1000", "Checking", A.ASSET, S.BANK)
        ar = acct("1200", "A/R", A.ASSET, S.ACCOUNTS_RECEIVABLE)
        undeposited = acct("1250", "Undeposited", A.ASSET, S.OTHER_CURRENT_ASSET)
        inventory = acct("1300", "Inventory", A.ASSET, S.INVENTORY)
        ap = acct("2000", "A/P", A.LIABILITY, S.ACCOUNTS_PAYABLE)
        self.card = acct("2100", "Visa", A.LIABILITY, S.CREDIT_CARD)
        self.loan = acct("2500", "Loan", A.LIABILITY, S.LONG_TERM_LIABILITY)
        opening = acct("3900", "Opening", A.EQUITY, S.EQUITY)
        self.owner = acct("3100", "Owner draws", A.EQUITY, S.EQUITY)
        sales = acct("4000", "Sales", A.INCOME, S.INCOME)
        returns = acct("4900", "Returns", A.INCOME, S.INCOME)
        cogs = acct("5000", "COGS", A.EXPENSE, S.COST_OF_GOODS_SOLD)
        self.freight = acct("6150", "Freight", A.EXPENSE, S.EXPENSE)
        bad_debt = acct("6200", "Bad debt", A.EXPENSE, S.EXPENSE)
        handling_exp = acct("6400", "Handling", A.EXPENSE, S.EXPENSE)
        shrink = acct("6500", "Shrinkage", A.EXPENSE, S.EXPENSE)
        writedown = acct("6510", "Write-down", A.EXPENSE, S.EXPENSE)
        self.rent = acct("6600", "Rent", A.EXPENSE, S.EXPENSE)

        s = SalesSettings.load()
        s.ar_account, s.undeposited_account, s.returns_account, s.bad_debt_account = ar, undeposited, returns, bad_debt
        s.save()
        p = PurchasingSettings.load()
        p.ap_account = ap
        p.save()
        inv = InventorySettings.load()
        inv.default_inventory_account, inv.default_cogs_account, inv.default_income_account = inventory, cogs, sales
        inv.shrinkage_account, inv.writedown_account, inv.opening_equity_account = shrink, writedown, opening
        inv.save()
        # Handling with no start date: the month-close check stays quiet, and every order is owed handling.
        h = HandlingSettings.load()
        h.vendor = Vendor.objects.create(name="Harbor Handling")
        h.expense_account = handling_exp
        h.save()
        add_rate(effective_from=day(10, 1), percent=D("55"), user=self.user)

        self.stock = [
            Item.objects.create(sku=sku, name=sku, item_type=ItemType.STOCK, costing_method=method,
                                purchase_cost=D("1.00"), income_account=sales, cogs_account=cogs,
                                inventory_account=inventory)
            for sku, method in (("FIFO", CostingMethod.FIFO), ("AVG", CostingMethod.WEIGHTED_AVERAGE))
        ]
        self.service = Item.objects.create(sku="SVC", name="Service", item_type=ItemType.NON_STOCK,
                                           income_account=sales)
        self.customers = [Customer.objects.create(name="One Co"), Customer.objects.create(name="Two Co")]
        self.vendors = [Vendor.objects.create(name="Acme Mfg"), Vendor.objects.create(name="Zed Parts")]

    # ---- helpers ----
    @staticmethod
    def pick(rows, n):
        rows = list(rows)
        return rows[n % len(rows)] if rows else None

    def open_(self, model, **kw):
        return model.objects.filter(status=DocStatus.OPEN, **kw).order_by("pk")

    def invoice_lines(self, a, qty, price):
        item = [self.stock[0], self.stock[1], self.service][a % 3]
        lines = [InvoiceLineSpec(item, qty, price)]
        if a % 4 == 3:
            lines.append(InvoiceLineSpec(self.service, 1, price))
        return lines

    # ---- operations ----
    def apply_op(self, op, a, b, month, n, cents):
        u = self.user
        when = day(month, n)
        amount = D(cents) / D(100)
        price = (D(cents) / D(1000)).quantize(D("0.01")) or D("0.01")
        qty = 1 + cents % 12
        customer, vendor, item = self.customers[a % 2], self.vendors[a % 2], self.stock[a % 2]
        allow_negative = bool(b % 2)

        if op == 0:  # invoice
            create_invoice(customer=customer, date=when, user=u, lines=self.invoice_lines(a, qty, price),
                           allow_negative=allow_negative)
        elif op == 1:  # edit an invoice
            inv = self.pick(self.open_(Invoice), a)
            if inv:
                lines = [InvoiceLineSpec(l.item, max(1, l.quantity + (1 if b % 3 else -1)), l.price,
                                         fulfillment=l.fulfillment, drop_ship_vendor=l.drop_ship_vendor,
                                         so_line=l.so_line)
                         for l in inv.lines.select_related("item", "so_line")]
                edit_invoice(inv, user=u, date=when if b % 4 == 0 else inv.date, lines=lines, terms=inv.terms,
                             ship_to=inv.ship_to, notes="", reason="r", allow_negative=allow_negative)
        elif op == 2:  # customer payment
            method = [PaymentMethod.CHECK, PaymentMethod.CASH, PaymentMethod.ACH][b % 3]
            apps = oldest_first(customer, amount) if b % 2 else []
            receive_payment(customer=customer, date=when, method=method, amount=amount, user=u,
                            bank_account=self.bank, applications=apps)
        elif op == 3:  # apply or remove a payment or credit
            if b % 3 == 0:
                apps = list(PaymentApplication.objects.filter(removed=False).order_by("pk"))
                app = self.pick(apps, a)
                if app:
                    remove_application(app, date=max(when, app.applied_on), user=u)
                return
            source = self.pick(list(self.open_(Payment)) + list(self.open_(CreditNote)), a)
            if source is None:
                return
            inv = self.pick(self.open_(Invoice, customer=source.customer), b)
            if inv is None:
                return
            left = payment_unapplied(source) if isinstance(source, Payment) else credit_unapplied(source)
            take = min(amount, left, invoice_balance(inv))
            if take <= 0:
                return
            apply = apply_payment if isinstance(source, Payment) else apply_credit
            apply(source, inv, take, date=max(when, source.date, inv.date), user=u)
        elif op == 4:  # credit note
            create_credit_note(customer=customer, date=when, user=u, reason="r",
                               lines=[CreditLineSpec("Allowance", amount)])
        elif op == 5:  # refund
            source = self.pick(list(self.open_(Payment)) + list(self.open_(CreditNote)), a)
            if source:
                left = payment_unapplied(source) if isinstance(source, Payment) else credit_unapplied(source)
                if left > 0:
                    issue_refund(source=source, date=max(when, source.date), bank_account=self.bank,
                                 method=RefundMethod.ACH, amount=min(amount, left), user=u)
        elif op == 6:  # deposit, or void one
            if b % 3 == 0:
                dep = self.pick(self.open_(Deposit), a)
                if dep:
                    void_deposit(dep, user=u, reason="r", date=max(when, dep.date) if b % 2 else None)
                return
            pool = list(undeposited_payments())
            if pool:
                chosen = pool[: 1 + a % len(pool)]
                make_deposit(payments=chosen, bank_account=self.bank, date=max([when] + [p.date for p in chosen]),
                             user=u)
        elif op == 7:  # bad debt write-off
            inv = self.pick((i for i in self.open_(Invoice) if invoice_balance(i) > 0), a)
            if inv:
                write_off(inv, date=max(when, inv.date), amount=min(amount, invoice_balance(inv)), reason="r", user=u)
        elif op == 8:  # void a sales document
            use = when if n % 3 == 0 else None
            kind = b % 4
            model = (Invoice, Payment, CreditNote, Refund)[kind]
            doc = self.pick(self.open_(model), a)
            if doc is None:
                return
            if use is not None and use < doc.date:
                use = None
            (void_invoice, void_payment, void_credit_note, void_refund)[kind](doc, user=u, reason="r", date=use)
        elif op == 9:  # purchase order, or a bill from one
            po = self.pick(PurchaseOrder.objects.filter(status="OPEN").order_by("pk"), a)
            if po is None or b % 3 == 0:
                create_po(vendor=vendor, date=when, user=u, lines=[POLineSpec(item, qty, price)])
                return
            quantities = {l.pk: min(po_remaining(l), qty) for l in po.lines.all() if po_remaining(l) > 0}
            if quantities:
                bill_from_po(po, date=max(when, po.date), vendor_invoice_number=f"P{cents}", quantities=quantities,
                             user=u, allow_duplicate=True,
                             expense_lines=[BillExpenseSpec(self.freight, amount)] if b % 2 else ())
        elif op == 10:  # bill
            items = [BillItemSpec(item, qty, price)] if b % 3 else []
            expenses = [BillExpenseSpec(self.freight, amount)] if not items or b % 2 else []
            adjustment = BillAdjustmentSpec(self.freight, D("-1.00") if a % 2 else D("2.50")) if b % 5 == 1 else None
            create_bill(vendor=vendor, date=when, vendor_invoice_number=f"B{cents}", user=u, item_lines=items,
                        expense_lines=expenses, allow_duplicate=True, adjustment=adjustment)
        elif op == 11:  # edit a bill
            bill = self.pick(self.open_(Bill), a)
            if bill:
                step = D("0.01") if b % 2 else D("-0.01")
                items = [BillItemSpec(l.item, l.quantity, max(D("0.01"), l.price + step), po_line=l.po_line)
                         for l in bill.item_lines.all()]
                expenses = [BillExpenseSpec(l.account, l.amount + D("1.00"))
                            for l in bill.expense_lines.all() if not l.is_adjustment]
                kept = bill.expense_lines.filter(is_adjustment=True).first()
                adjustment = BillAdjustmentSpec(kept.account, kept.amount) if kept else None
                edit_bill(bill, user=u, date=when if b % 4 == 0 else bill.date,
                          vendor_invoice_number=bill.vendor_invoice_number, item_lines=items, expense_lines=expenses,
                          allow_duplicate=True, allow_negative=allow_negative, adjustment=adjustment)
        elif op == 12:  # pay a bill
            bill = self.pick((x for x in self.open_(Bill) if bill_balance(x) > 0), a)
            if bill:
                method = [VM.ACH, VM.CHECK, VM.CARD][b % 3]
                pay = min(amount, bill_balance(bill))
                extra = D("3.00") if n % 4 == 0 else ZERO
                pay_vendor(vendor=bill.vendor, date=max(when, bill.date), method=method, amount=pay + extra,
                           paid_from=self.card if method == VM.CARD else self.bank, user=u,
                           check_number=f"C{cents}", applications=[(bill, pay)])
        elif op == 13:  # vendor credit, or apply one
            credit = self.pick((c for c in self.open_(VendorCredit) if vendor_credit_unapplied(c) > 0), a)
            bill = self.pick((x for x in self.open_(Bill, vendor=credit.vendor) if bill_balance(x) > 0), b) \
                if credit else None
            if credit and bill and b % 2:
                apply_vendor_credit(credit, bill, min(amount, vendor_credit_unapplied(credit), bill_balance(bill)),
                                    date=max(when, credit.date, bill.date), user=u)
            elif b % 3:
                create_return_credit(vendor=vendor, date=when, user=u, reason="r",
                                     lines=[ReturnLineSpec(item, qty, amount if b % 4 == 1 else None)],
                                     allow_negative=allow_negative)
            else:
                create_allowance_credit(vendor=vendor, date=when, user=u, reason="r",
                                        lines=[AllowanceLineSpec(self.freight, amount)])
        elif op == 14:  # void a purchasing document
            use = when if n % 3 == 0 else None
            kind = b % 3
            doc = self.pick(self.open_((Bill, VendorPayment, VendorCredit)[kind]), a)
            if doc is None:
                return
            if use is not None and use < doc.date:
                use = None
            if kind == 0:
                void_bill(doc, user=u, reason="r", date=use, allow_negative=allow_negative)
            elif kind == 1:
                void_vendor_payment(doc, user=u, reason="r", date=use)
            else:
                void_vendor_credit(doc, user=u, reason="r", date=use, allow_negative=allow_negative)
        elif op == 15:  # sales order with drop-ship and stock lines, and its drop-ship PO
            lines = [OrderLineSpec(item, qty, D("9.00"), fulfillment=Fulfillment.DROP_SHIP,
                                   drop_ship_vendor=self.vendors[b % 2].name)]
            if b % 3 == 0:
                lines.append(OrderLineSpec(self.stock[(a + 1) % 2], 1 + qty % 3, D("6.00")))
            order = create_order(customer=customer, date=when, user=u, lines=lines)
            create_drop_ship_pos(order, user=u, date=when)
        elif op == 16:  # invoice part of an order
            order = self.pick(SalesOrder.objects.filter(status="OPEN").order_by("pk"), a)
            if order:
                from sales.posting.orders import remaining

                quantities = {l.pk: min(remaining(l), 1 + qty % 4) for l in order.lines.all() if remaining(l) > 0}
                if quantities:
                    invoice_from_order(order, date=max(when, order.date), quantities=quantities, user=u,
                                       allow_negative=allow_negative)
        elif op == 17:  # stock adjustment
            change = qty if b % 2 else -qty
            record_movements(kind=MovementKind.ADJUSTMENT, date=when, user=u, allow_negative=bool(b % 4 == 1),
                             lines=[StockLine(item, change, reason="r",
                                              unit_cost=price if change > 0 else None)])
        elif op == 18:  # value adjustment
            record_value_adjustment(item=item, date=when, amount=D("1.25") if b % 2 else D("-0.75"), reason="r",
                                    user=u)
        elif op == 19:  # void a manual stock movement
            moves = StockMovement.objects.filter(
                voided=False, source_type="items.movement",
                kind__in=[MovementKind.ADJUSTMENT, MovementKind.VALUE_ADJUSTMENT]).order_by("pk")
            m = self.pick(moves, a)
            if m:
                void_movement(m, user=u, reason="r", date=max(when, m.date) if b % 2 else None,
                              allow_negative=allow_negative)
        elif op == 20:  # manual journal entry, or void one
            manual = JournalEntry.objects.filter(status=EntryStatus.POSTED, source_type="").order_by("pk")
            if b % 3 == 0 and manual.exists():
                void_entry(self.pick(manual, a), user=u, reason="r")
                return
            debit, credit = [(self.rent, self.bank), (self.bank, self.loan), (self.owner, self.bank),
                             (self.freight, self.card)][b % 4]
            post_entry(date=when, user=u, memo="manual",
                       lines=[LineSpec(debit, debit=amount), LineSpec(credit, credit=amount)])
        else:  # close October, or reopen it
            year, mon = MONTHS[0]
            if b % 2:
                close_period(year, mon, u, override_reason="" if not close_problems(year, mon) else "stress")
            else:
                reopen_period(year, mon, u, reason="r")

    # ---- invariants ----
    def quick_checks(self):
        problems = (sales_checks.ar_check() + sales_checks.undeposited_check() + sales_checks.document_check()
                    + purchasing_checks.ap_check() + purchasing_checks.document_check() + check_invariants())
        tb = trial_balance(FAR)
        if tb.total_debit != tb.total_credit:
            problems.append(f"Trial balance: {tb.total_debit} debits, {tb.total_credit} credits")
        bs = balance_sheet(FAR)
        if bs.total_assets != bs.total_liabilities_and_equity:
            problems.append(f"Balance sheet: {bs.total_assets} vs {bs.total_liabilities_and_equity}")
        diff = inventory_valuation(FAR).difference
        if diff:
            problems.append(f"Inventory valuation differs from the ledger by {diff}")
        return problems

    def drop_ship_checks(self):
        """The stored drop-ship matching equals a rebuild from scratch and the profit page's as-of replay."""
        def snapshot():
            return sorted(DropShipAllocation.objects.values_list("bill_item_line_id", "invoice_line_id", "quantity"))

        problems = []
        before = snapshot()
        billed_before = sorted(InvoiceLine.objects.values_list("pk", "drop_ship_billed"))
        so_lines = set(InvoiceLine.objects.filter(so_line__isnull=False).values_list("so_line_id", flat=True))
        dropship.rebuild(so_lines)
        if snapshot() != before:
            problems.append("Drop-ship matching drifted from a rebuild")
        if sorted(InvoiceLine.objects.values_list("pk", "drop_ship_billed")) != billed_before:
            problems.append("Drop-ship billed flags drifted from a rebuild")
        invoices = list(handling_profit._invoices(FAR))
        replay = handling_profit._drop_ship_matching(invoices, FAR)
        stored = {}
        for _, line_id, q in before:
            stored[line_id] = stored.get(line_id, 0) + q
        for line_id, (_, allocated) in replay.items():
            if allocated != stored.get(line_id, 0):
                problems.append(f"Profit replay allocates {allocated} to invoice line {line_id}, "
                                f"the matching {stored.get(line_id, 0)}")
        return problems

    def handling_checks(self):
        problems = []
        for o in handling_profit.orders(FAR):
            if o.profit != o.net_sales - o.cost:
                problems.append(f"{o.key}: profit {o.profit} isn't net sales less cost")
            if o.owed < 0:
                problems.append(f"{o.key}: handling owed is below zero")
            one = handling_profit.order_profit(o.key, FAR)
            if (one.sales, one.credits, one.cost, one.owed) != (o.sales, o.credits, o.cost, o.owed):
                problems.append(f"{o.key}: the order page and the order list disagree")
        return problems

    @staticmethod
    def activity(account, start, end):
        from django.db.models import Sum

        from ledger.models import JournalLine

        t = JournalLine.objects.in_ledger().filter(account=account, entry__date__gte=start,
                                                   entry__date__lte=end).aggregate(d=Sum("debit"), c=Sum("credit"))
        return (t["d"] or ZERO) - (t["c"] or ZERO)

    def report_checks(self):
        problems = []
        for start, end in ((START, day(10, 31)), (day(11, 1), END), (START, END)):
            label = f"{start}..{end}"
            for name, report in (("Sales by customer", sales_by_customer), ("Purchases by vendor", purchases_by_vendor),
                                 ("Sales by item", sales_by_item), ("Purchases by item", purchases_by_item),
                                 ("Cash flow", cash_flow)):
                diff = report(start, end).difference
                if diff:
                    problems.append(f"{name} {label} is off by {diff}")
            written_off = sales_by_customer(start, end).total.written_off
            bad_debt = self.activity(SalesSettings.load().bad_debt_account, start, end)
            if written_off != bad_debt:
                problems.append(f"Sales by customer shows {written_off} written off, bad debt moved {bad_debt} ({label})")
            bs_start = balance_sheet(start - timedelta(days=1))
            bs_end = balance_sheet(end)
            pnl = profit_and_loss(start, end)
            if bs_end.current_year_earnings - bs_start.current_year_earnings != pnl.net_income:
                problems.append(f"Balance sheet earnings moved {bs_end.current_year_earnings} - "
                                f"{bs_start.current_year_earnings}, the P&L says {pnl.net_income} ({label})")
        for (year, mon) in MONTHS:
            month_end = date(year, mon, 30 if mon == 11 else 31)
            for name, report in (("A/R aging", ar_aging), ("A/P aging", ap_aging)):
                diff = report(month_end).difference
                if diff:
                    problems.append(f"{name} {month_end} is off by {diff}")
            if inventory_valuation(month_end).difference:
                problems.append(f"Inventory valuation {month_end} differs from the ledger")
            blocking = close_problems(year, mon)
            if blocking:
                problems.append(f"{year}-{mon:02d} can't close: {blocking}")
        for n in range(0, (END - START).days + 1, 3):
            as_of = START + timedelta(days=n)
            problems += [f"{as_of}: {p}" for p in sales_checks.ar_check(as_of) + sales_checks.undeposited_check(as_of)
                         + purchasing_checks.ap_check(as_of)]
        return problems

    @given(ops=st.lists(
        st.tuples(st.sampled_from(range(22)), st.integers(0, 11), st.integers(0, 11), st.sampled_from((10, 11)),
                  st.integers(1, 28), st.integers(100, 60000)),
        min_size=4, max_size=30))
    # Always run once: a drop-ship order billed in two pieces, invoiced in parts, a return, and October closed.
    @example(ops=[
        (10, 0, 1, 10, 2, 5000), (15, 0, 0, 10, 5, 1005), (15, 1, 3, 10, 6, 1203), (9, 0, 1, 10, 8, 2000),
        (16, 0, 1, 10, 9, 500), (9, 1, 2, 10, 12, 1500), (16, 1, 2, 10, 15, 300), (16, 0, 0, 10, 16, 900),
        (8, 0, 0, 10, 17, 100), (0, 2, 0, 10, 18, 4100), (2, 0, 1, 10, 19, 20000), (6, 1, 1, 10, 20, 100),
        (13, 0, 2, 10, 22, 700), (12, 0, 1, 10, 25, 9000), (21, 0, 1, 10, 28, 100), (11, 1, 1, 11, 3, 100),
        (16, 0, 0, 11, 4, 900), (7, 1, 0, 11, 6, 1500), (17, 0, 1, 11, 9, 500), (18, 0, 1, 11, 10, 100),
        (19, 0, 1, 11, 14, 100), (20, 0, 1, 11, 20, 4400),
    ])
    @hyp_settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    def test_books_tie_out_after_any_sequence(self, ops):
        applied = []
        for op in ops:
            try:
                self.apply_op(*op)
            except REFUSED as exc:
                event(f"op {op[0]:02d} refused: {type(exc).__name__}")
                continue
            event(f"op {op[0]:02d} ran")
            applied.append(op)
            assert self.quick_checks() == [], applied
        assert self.drop_ship_checks() == [], applied
        assert self.handling_checks() == [], applied
        assert self.report_checks() == [], applied
