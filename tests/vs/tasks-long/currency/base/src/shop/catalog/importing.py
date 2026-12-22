"""Loading a price list of products from a CSV file.

The columns are `sku`, `name` and `price`, and optionally `category`. A SKU
that is known gets the new price; its name and category stay. The file is
taken as a whole: one bad row and nothing is changed.
"""
from .. import csvfile
from ..db.connect import transaction
from ..errors import ShopError
from ..money import parse_amount
from . import prices, products

REQUIRED = ("sku", "name", "price")
OPTIONAL = ("category",)


def _apply(conn, row, date):
    price = parse_amount(row["price"])
    known = products.find(conn, row["sku"])
    if known is None:
        products.add(conn, row["sku"], row["name"], price, row.get("category") or None)
        return "added"
    if known["price_cents"] == price:
        return None
    prices.change(conn, row["sku"], price, date)
    return "repriced"


def load(conn, path, date=None):
    """Import the file; returns how many products were added and repriced."""
    counts = {"added": 0, "repriced": 0}
    with transaction(conn):
        for number, row in csvfile.read(path, REQUIRED, OPTIONAL):
            try:
                outcome = _apply(conn, row, date)
            except ShopError as error:
                raise ShopError("%s line %d: %s" % (path, number, error))
            if outcome:
                counts[outcome] += 1
    return counts
