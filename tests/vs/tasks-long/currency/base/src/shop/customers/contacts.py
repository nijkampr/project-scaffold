"""Who to talk to at a customer: a contact person, a mail address and a phone.

All three are optional. An empty text removes what was there.
"""
import re

from ..db.connect import transaction
from ..errors import require
from . import customers

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE = re.compile(r"^\+?[0-9][0-9 ()-]{2,24}$")

FIELDS = ("contact", "email", "phone")


def _clean(name, value):
    text = value.strip()
    if text == "":
        return None
    if name == "email":
        require(_EMAIL.match(text) is not None, "not an email address: %r" % value)
    elif name == "phone":
        require(_PHONE.match(text) is not None, "not a phone number: %r" % value)
    else:
        require(len(text) <= 80, "a contact name is at most 80 characters")
    return text


def edit(conn, customer_id, name=None, contact=None, email=None, phone=None, limit_cents=None):
    """Change the given fields of a customer; a field left at None stays."""
    customers.get(conn, customer_id)
    given = {"contact": contact, "email": email, "phone": phone}
    require(name is not None or limit_cents is not None
            or any(value is not None for value in given.values()),
            "nothing to change")
    with transaction(conn):
        if name is not None:
            customers.rename(conn, customer_id, name)
        if limit_cents is not None:
            customers.set_limit(conn, customer_id, limit_cents)
        for field in FIELDS:
            if given[field] is not None:
                conn.execute(
                    "UPDATE customers SET %s = ? WHERE id = ?" % field,
                    (_clean(field, given[field]), customer_id))
