"""What comes in from the menu and the orders."""
import logging

log = logging.getLogger("intake")


def recipe(conn, box, portions, sku, packs, from_day, until_day=None):
    """A line of the menu."""
    with conn:
        conn.execute("INSERT OR REPLACE INTO recipe VALUES (?, ?, ?, ?, ?, ?)",
                     (box, portions, sku, packs, from_day, until_day))
    log.info("recipe came box=%s portions=%d sku=%s packs=%d from=%s until=%s", box, portions, sku, packs, from_day,
             until_day or "-")


def product(conn, sku, name, supplier, cost_cents):
    with conn:
        conn.execute("INSERT OR REPLACE INTO products VALUES (?, ?, ?, ?)", (sku, name, supplier, cost_cents))


def order(conn, ident, box, portions, day, state="ok"):
    with conn:
        conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)", (ident, box, portions, day, state))
