"""Columns and sort keys for the customer list (spec 2.1)."""
from core.listing import ROW, Column, ListSpec, text

CUSTOMERS = ListSpec("customers", [
    Column("name", "Customer", text("name"), always=True),
    Column("contact", "Contact", text("contact_name")),
    Column("terms", "Terms", "terms"),
    Column("balance", "Balance", ROW, num=True),
    Column("status", "Status"),
    Column("email", "Email", text("email"), default=False),
    Column("phone", "Phone", "phone", default=False),
    Column("resale", "Resale certificate", text("resale_certificate"), default=False),
], default_sort="name")
