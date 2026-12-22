"""Supplier records. A supplier has the currency it usually invoices in."""
import re

from ..db.connect import insert
from ..errors import found, require
from ..money import SHOP_CURRENCY

_CODE = re.compile(r"^[A-Z]{3}$")


def add(conn, name, currency=SHOP_CURRENCY):
    """Add a supplier and return the id."""
    require((name or "").strip() != "", "a supplier needs a name")
    require(_CODE.match(currency or "") is not None, "not a currency code: %r" % currency)
    return insert(conn, "suppliers", {"name": name.strip(), "currency": currency})


def get(conn, supplier_id):
    row = conn.execute(
        "SELECT id, name, currency FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
    return found(row, "supplier", supplier_id)


def all_suppliers(conn):
    return conn.execute("SELECT id, name, currency FROM suppliers ORDER BY id").fetchall()
