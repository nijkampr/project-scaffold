"""Supplier records. A supplier has the currency it usually invoices in."""
import re

from ..db.connect import insert
from ..errors import found, require
from ..money import SHOP_CURRENCY

_CODE = re.compile(r"^[A-Z]{3}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _check_email(email):
    require(not email or _EMAIL.match(email) is not None,
            "not an email address: %r" % email)


def add(conn, name, currency=SHOP_CURRENCY, email=None):
    """Add a supplier and return the id."""
    require((name or "").strip() != "", "a supplier needs a name")
    require(_CODE.match(currency or "") is not None, "not a currency code: %r" % currency)
    _check_email(email)
    return insert(conn, "suppliers",
                  {"name": name.strip(), "currency": currency, "email": email or None})


def get(conn, supplier_id):
    row = conn.execute(
        "SELECT id, name, currency, email FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
    return found(row, "supplier", supplier_id)


def all_suppliers(conn):
    return conn.execute("SELECT id, name, currency, email FROM suppliers ORDER BY id").fetchall()


def set_email(conn, supplier_id, email):
    """Where purchase questions go; an empty text removes it."""
    get(conn, supplier_id)
    _check_email(email)
    conn.execute("UPDATE suppliers SET email = ? WHERE id = ?", (email or None, supplier_id))
