"""Loading customers from a CSV file, for a shop that starts with a list.

The column `name` is required. `contact`, `email` and `phone` fill the contact
data, and `street`, `city` and `country` make a first address when a street is
given. The file is taken as a whole.
"""
from .. import csvfile
from ..db.connect import transaction
from ..errors import ShopError
from . import addresses, contacts, customers

REQUIRED = ("name",)
OPTIONAL = ("contact", "email", "phone", "street", "city", "country")


def _apply(conn, row):
    customer_id = customers.add(conn, row["name"])
    given = {name: row[name] for name in contacts.FIELDS if row.get(name)}
    if given:
        contacts.edit(conn, customer_id, **given)
    if row.get("street"):
        addresses.add(conn, customer_id, row["street"], row.get("city"),
                      row.get("country") or "NL")


def load(conn, path):
    """Import the file and return the number of customers added."""
    count = 0
    with transaction(conn):
        for number, row in csvfile.read(path, REQUIRED, OPTIONAL):
            try:
                _apply(conn, row)
            except ShopError as error:
                raise ShopError("%s line %d: %s" % (path, number, error))
            count += 1
    return count
