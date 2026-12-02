"""Columns and sort keys for the journal entry list (spec 2.1)."""
from core.listing import Column, ListSpec, text

JOURNAL = ListSpec("journal_entries", [
    Column("date", "Date", "date"),
    Column("entry", "Entry", "id", always=True),
    Column("reference", "Reference", text("reference")),
    Column("memo", "Memo", text("memo")),
    Column("source", "Source", "source_type"),
    Column("status", "Status", "status"),
    Column("amount", "Amount", "amount", num=True),
    Column("created_by", "Created by", text("created_by__username"), default=False),
    Column("posted_by", "Posted by", text("posted_by__username"), default=False),
], default_sort="-date")
