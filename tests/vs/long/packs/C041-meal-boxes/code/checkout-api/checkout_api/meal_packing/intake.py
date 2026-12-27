"""What comes in from the menu and the orders."""
import logging

from checkout_api.meal_packing import store

log = logging.getLogger("intake")


def recipe(conn, box, portions, sku, packs, from_day, until_day=None):
    """A line of the menu. A line that comes again may bring the day it ends."""
    with conn:
        conn.execute("INSERT INTO recipe VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (box, portions, sku, from_day) DO UPDATE SET "
                     "packs = excluded.packs, until_day = COALESCE(excluded.until_day, until_day)",
                     (box, portions, sku, packs, from_day, until_day))
    log.info("recipe came box=%s portions=%d sku=%s packs=%d from=%s until=%s", box, portions, sku, packs, from_day,
             until_day or "-")


def product(conn, sku, name):
    with conn:
        conn.execute("INSERT OR REPLACE INTO products VALUES (?, ?)", (sku, name))


def order(conn, ident, box, portions, day, state="ok"):
    with conn:
        conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)", (ident, box, portions, day, state))


def delivery(conn, sku, packs, at, ref):
    with conn:
        store.move(conn, sku, at, packs, "delivery", ref)
    log.info("delivery taken sku=%s packs=%d ref=%s", sku, packs, ref)
