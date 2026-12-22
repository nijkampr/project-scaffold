"""Loading a full export into an empty database.

A file made by an earlier version may lack fields that were added since; such
a field gets its default. A field that is not known is refused, so nothing is
dropped without a word.
"""
import json
import sqlite3

from ..db.connect import insert, transaction
from ..errors import ShopError, require
from ..maintenance import rebuild
from .json_export import FORMAT

REQUIRED = object()

# table -> field -> the value used when a record does not have the field
TABLES = (
    ("categories", {"id": REQUIRED, "name": REQUIRED}),
    ("suppliers", {"id": REQUIRED, "name": REQUIRED, "currency": REQUIRED, "email": None}),
    ("products", {"id": REQUIRED, "sku": REQUIRED, "name": REQUIRED, "price_cents": REQUIRED,
                  "category_id": REQUIRED, "reorder_level": None, "retired": 0,
                  "supplier_id": None}),
    ("price_history", {"id": REQUIRED, "product_id": REQUIRED, "price_cents": REQUIRED,
                       "date": None}),
    ("customers", {"id": REQUIRED, "name": REQUIRED, "limit_cents": None, "contact": None,
                   "email": None, "phone": None, "blocked_reason": None}),
    ("addresses", {"id": REQUIRED, "customer_id": REQUIRED, "street": REQUIRED,
                   "city": REQUIRED, "country": REQUIRED}),
    ("orders", {"id": REQUIRED, "customer_id": REQUIRED, "address_id": REQUIRED,
                "status": REQUIRED, "date": REQUIRED, "confirm_date": REQUIRED,
                "due_date": REQUIRED, "copied_from": REQUIRED, "reference": None,
                "currency": "EUR", "fx_ppm": 1000000}),
    ("order_lines", {"id": REQUIRED, "order_id": REQUIRED, "line_no": REQUIRED,
                     "product_id": REQUIRED, "description": REQUIRED, "qty": REQUIRED,
                     "unit_cents": REQUIRED, "discount_bp": REQUIRED, "vat_bp": REQUIRED,
                     "kind": "goods"}),
    ("order_notes", {"id": REQUIRED, "order_id": REQUIRED, "date": REQUIRED,
                     "text": REQUIRED}),
    ("audit", {"id": REQUIRED, "order_id": REQUIRED, "action": REQUIRED, "fields": REQUIRED}),
    ("payments", {"id": REQUIRED, "order_id": REQUIRED, "date": REQUIRED,
                  "amount_cents": REQUIRED, "reference": None}),
    ("returns", {"id": REQUIRED, "order_id": REQUIRED, "date": REQUIRED, "reason": None,
                 "restock": 1}),
    ("return_lines", {"id": REQUIRED, "return_id": REQUIRED, "line_no": REQUIRED,
                      "qty": REQUIRED, "net_cents": REQUIRED, "vat_cents": REQUIRED}),
    ("purchase_invoices", {"id": REQUIRED, "supplier_id": REQUIRED, "number": REQUIRED,
                           "date": REQUIRED, "currency": REQUIRED, "fx_ppm": REQUIRED}),
    ("purchase_lines", {"id": REQUIRED, "invoice_id": REQUIRED, "line_no": REQUIRED,
                        "product_id": REQUIRED, "qty": REQUIRED, "unit_cents": REQUIRED}),
    ("receipts", {"id": REQUIRED, "invoice_id": REQUIRED, "date": REQUIRED}),
    ("stock_movements", {"id": REQUIRED, "product_id": REQUIRED, "qty": REQUIRED,
                         "reason": REQUIRED, "ref": REQUIRED, "date": REQUIRED}),
    ("stock_counts", {"id": REQUIRED, "date": REQUIRED, "closed": REQUIRED}),
    ("stock_count_lines", {"id": REQUIRED, "count_id": REQUIRED, "product_id": REQUIRED,
                           "expected": REQUIRED, "counted": REQUIRED}),
)


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            content = json.load(handle)
    except (ValueError, UnicodeDecodeError) as error:
        raise ShopError("%s is not a JSON file: %s" % (path, error))
    require(isinstance(content, dict) and content.get("format") == FORMAT,
            "%s is not an export of format %d" % (path, FORMAT))
    known = {table for table, _ in TABLES} | {"format"}
    unknown = sorted(set(content) - known)
    require(not unknown, "unknown section in export: %s" % ", ".join(unknown))
    return content


_NUMBERS = ("id", "qty", "line_no", "orders", "ref", "copied_from", "reorder_level",
            "retired", "restock", "closed", "expected", "counted")
_NUMBER_ENDINGS = ("_id", "_cents", "_bp", "_ppm")


def _check_value(table, name, value):
    """A value must be of the kind its column holds; only null may stand in."""
    if value is None:
        return
    if name in _NUMBERS or name.endswith(_NUMBER_ENDINGS):
        right = isinstance(value, int) and not isinstance(value, bool)
        require(right, "%s.%s: must be a whole number" % (table, name))
    else:
        require(isinstance(value, str), "%s.%s: must be text" % (table, name))


def _record(table, fields, item):
    require(isinstance(item, dict), "%s: a record must be an object" % table)
    unknown = sorted(set(item) - set(fields))
    require(not unknown, "%s: unknown field %s" % (table, ", ".join(unknown)))
    values = {}
    for name, default in fields.items():
        value = item.get(name, default)
        require(value is not REQUIRED, "%s: a record has no field %s" % (table, name))
        _check_value(table, name, value)
        values[name] = value
    return values


def _check_empty(conn):
    for table, _ in TABLES:
        row = conn.execute("SELECT 1 FROM %s LIMIT 1" % table).fetchone()
        require(row is None, "import needs an empty database, %s has records" % table)


def load(conn, path):
    """Import the file and return the number of records."""
    content = _load(path)
    _check_empty(conn)
    count = 0
    try:
        with transaction(conn):
            for table, fields in TABLES:
                items = content.get(table, [])
                require(isinstance(items, list), "%s: must be a list" % table)
                for item in items:
                    insert(conn, table, _record(table, fields, item))
                    count += 1
            rebuild.rebuild(conn)
    except sqlite3.IntegrityError as error:
        raise ShopError("the records of %s do not fit together: %s" % (path, error))
    return count
