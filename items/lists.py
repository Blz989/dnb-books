"""Columns and sort keys for the item and adjustment lists (spec 2.1)."""
from core.listing import ROW, Column, ListSpec, text

ITEMS = ListSpec("items", [
    Column("sku", "SKU", text("sku"), always=True),
    Column("name", "Name", text("name")),
    Column("category", "Category", text("category__name")),
    Column("type", "Kind", "item_type"),
    Column("on_hand", "On hand", ROW, num=True),
    Column("unit_cost", "Unit cost", num=True),
    Column("value", "Value", ROW, num=True),
    Column("sale_price", "Sale price", "sale_price", num=True, default=False),
    Column("purchase_cost", "Purchase cost", "purchase_cost", num=True, default=False),
    Column("unit", "Unit", text("unit"), default=False),
    Column("vendor_part", "Vendor part number", text("vendor_part_number"), default=False),
    Column("reorder_point", "Reorder point", "reorder_point", num=True, default=False),
], default_sort="sku")

ADJUSTMENTS = ListSpec("adjustments", [
    Column("date", "Date", "date"),
    Column("sku", "SKU", text("item__sku"), always=True),
    Column("kind", "Kind", "kind"),
    Column("quantity", "Quantity", "quantity", num=True),
    Column("value", "Value", "total_cost", num=True),
    Column("reason", "Reason", text("reason")),
    Column("entry", "Entry", "journal_entry_id"),
    Column("user", "User", text("created_by__username")),
    Column("item_name", "Item name", text("item__name"), default=False),
], default_sort="-date")
