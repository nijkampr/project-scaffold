"""One card per box: every ingredient a box of that name can have on a day."""
import logging

log = logging.getLogger("cards")


def recipe(conn, box, portions, sku, packs, from_day, until_day=None):
    with conn:
        conn.execute("INSERT INTO recipe VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (box, portions, sku, from_day) DO UPDATE SET "
                     "packs = excluded.packs, until_day = COALESCE(excluded.until_day, until_day)",
                     (box, portions, sku, packs, from_day, until_day))


def product(conn, sku, name, allergen):
    with conn:
        conn.execute("INSERT OR REPLACE INTO products VALUES (?, ?, ?)", (sku, name, allergen))


def run(conn, day):
    """Writes the cards again from the lines that hold on the day. Returns the number of boxes."""
    rows = conn.execute("SELECT DISTINCT r.box, r.sku, p.allergen FROM recipe r JOIN products p USING (sku) WHERE r.from_day "
                        "<= ? AND (r.until_day IS NULL OR r.until_day > ?) ORDER BY r.box, r.sku", (day, day)).fetchall()
    boxes = sorted({row["box"] for row in rows})
    with conn:
        conn.execute("DELETE FROM cards")
        conn.executemany("INSERT INTO cards VALUES (?, ?, ?)", [tuple(row) for row in rows])
    for box in boxes:
        log.info("card written box=%s day=%s lines=%d", box, day, sum(row["box"] == box for row in rows))
    return len(boxes)
