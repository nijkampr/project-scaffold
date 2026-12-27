"""What comes in from the menu, the price list and the handhelds."""
import logging

log = logging.getLogger("intake")


def recipe(conn, box, portions, sku, packs, from_day, until_day=None):
    with conn:
        conn.execute("INSERT INTO recipe VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (box, portions, sku, from_day) DO UPDATE SET "
                     "packs = excluded.packs, until_day = COALESCE(excluded.until_day, until_day)",
                     (box, portions, sku, packs, from_day, until_day))


def product(conn, sku, name, shelf_cents):
    with conn:
        conn.execute("INSERT OR REPLACE INTO products VALUES (?, ?, ?)", (sku, name, shelf_cents))


def miss(conn, order, box, portions, day, name, packs, sku=None):
    """One ingredient that was not in the box. A message that comes again changes nothing."""
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO misses VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (order, name, sku, packs, box, portions, day)).rowcount
    if new:
        log.info("miss taken order=%s box=%s name=%s sku=%s packs=%d", order, box, name.replace(" ", "_"), sku or "-",
                 packs)
