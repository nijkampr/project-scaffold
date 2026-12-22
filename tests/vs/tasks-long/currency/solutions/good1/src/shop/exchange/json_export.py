"""The full export: every record of the database as one JSON file.

The daily summary is not a record and is left out. Records are listed in an
order in which they can be put back, each table by id.
"""
import json

FORMAT = 1

# table -> the fields of its records, in the order they are written
TABLES = (
    ("categories", ("id", "name")),
    ("suppliers", ("id", "name", "currency", "email")),
    ("products", ("id", "sku", "name", "price_cents", "category_id", "reorder_level",
                  "retired", "supplier_id")),
    ("price_history", ("id", "product_id", "price_cents", "date")),
    ("customers", ("id", "name", "limit_cents", "contact", "email", "phone",
                   "blocked_reason")),
    ("addresses", ("id", "customer_id", "street", "city", "country")),
    ("orders", ("id", "customer_id", "address_id", "status", "date", "confirm_date",
                "due_date", "copied_from", "reference", "currency", "fx_ppm")),
    ("order_lines", ("id", "order_id", "line_no", "product_id", "description", "qty",
                     "unit_cents", "discount_bp", "vat_bp", "kind")),
    ("order_notes", ("id", "order_id", "date", "text")),
    ("audit", ("id", "order_id", "action", "fields")),
    ("payments", ("id", "order_id", "date", "amount_cents", "reference")),
    ("returns", ("id", "order_id", "date", "reason", "restock")),
    ("return_lines", ("id", "return_id", "line_no", "qty", "net_cents", "vat_cents")),
    ("purchase_invoices", ("id", "supplier_id", "number", "date", "currency", "fx_ppm")),
    ("purchase_lines", ("id", "invoice_id", "line_no", "product_id", "qty", "unit_cents")),
    ("receipts", ("id", "invoice_id", "date")),
    ("stock_movements", ("id", "product_id", "qty", "reason", "ref", "date")),
    ("stock_counts", ("id", "date", "closed")),
    ("stock_count_lines", ("id", "count_id", "product_id", "expected", "counted")),
)


def records(conn, table, fields):
    sql = "SELECT %s FROM %s ORDER BY id" % (", ".join(fields), table)
    return [{name: row[name] for name in fields} for row in conn.execute(sql)]


def data(conn):
    """The whole database as one dictionary."""
    result = {"format": FORMAT}
    for table, fields in TABLES:
        result[table] = records(conn, table, fields)
    return result


def write(conn, path):
    """Write the export to a file and return the number of records."""
    result = data(conn)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1, ensure_ascii=True)
        handle.write("\n")
    return sum(len(result[table]) for table, _ in TABLES)
