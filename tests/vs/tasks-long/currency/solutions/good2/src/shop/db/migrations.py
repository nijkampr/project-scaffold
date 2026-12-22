"""Numbered migration steps.

A new database is made by running every step, so it cannot differ from an
upgraded one. The number of the last step that ran is kept in
PRAGMA user_version.
"""
from ..errors import ShopError
from . import schema

STEPS = (
    (1, "orders, customers and products", schema.CORE_TABLES),
    (2, "returns and the daily summary", schema.RETURN_TABLES),
    (3, "purchasing and stock", schema.PURCHASING_TABLES),
    (4, "line kinds, credit limits, reorder levels", schema.LATER_COLUMNS),
    (5, "order references and notes, contact data", schema.ORDER_AND_CONTACT_COLUMNS),
    (6, "price dates, preferred suppliers, stock counts", schema.CATALOG_AND_STOCK),
    (7, "return reasons, payment references", schema.RETURN_AND_PAYMENT_COLUMNS),
    (8, "orders in another currency", schema.ORDER_CURRENCY_COLUMNS),
)

SCHEMA_VERSION = 8


def version(conn):
    """The schema version of a database file, 0 for an empty one."""
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate(conn):
    """Run the steps the database does not have yet."""
    current = version(conn)
    if current > SCHEMA_VERSION:
        raise ShopError(
            "database has schema %d, this program knows up to %d" % (current, SCHEMA_VERSION))
    for number, _title, statements in STEPS:
        if number <= current:
            continue
        conn.execute("BEGIN")
        try:
            for statement in statements:
                conn.execute(statement)
            conn.execute("PRAGMA user_version = %d" % number)
        except Exception:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
