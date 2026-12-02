"""Columns and sort keys for the transfer list (spec 2.1)."""
from core.listing import Column, ListSpec, text

TRANSFERS = ListSpec("transfers", [
    Column("number", "Transfer", "id", always=True),
    Column("date", "Date", "date"),
    Column("kind", "Kind", "kind"),
    Column("from", "From", text("from_account__ledger_account__name")),
    Column("to", "To", text("to_account__ledger_account__name")),
    Column("amount", "Amount", "amount", num=True),
    Column("principal", "Principal", "principal", num=True),
    Column("interest", "Interest", "interest", num=True),
    Column("created_by", "Created by", text("created_by__username"), default=False),
], default_sort="-date")
