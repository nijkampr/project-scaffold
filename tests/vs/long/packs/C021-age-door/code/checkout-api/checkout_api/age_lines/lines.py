"""Which drops of a day need an ID at the door."""
import logging

log = logging.getLogger("lines")

RESTRICTED = ("beer", "wine", "spirits", "tobacco")


def restricted(article):
    """Whether an article is for adults only. Articles of the old catalogue have no age yet: their aisle says it."""
    if article["min_age"] is None:
        return article["aisle"] in RESTRICTED
    return article["min_age"] > 0


def of_day(conn, day):
    """[(drop, [skus that need an ID])] of one day, by round and door."""
    found = []
    for drop in conn.execute("SELECT * FROM drops WHERE day = ? ORDER BY round, door, id", (day,)):
        rows = conn.execute("SELECT a.* FROM items i JOIN articles a USING (sku) WHERE i.drop_id = ? ORDER BY a.sku",
                            (drop["id"],)).fetchall()
        skus = [row["sku"] for row in rows if restricted(row)]
        if skus:
            found.append((drop, skus))
            log.info("drop listed drop=%s order=%s round=%s door=%s skus=%d", drop["id"], drop["order_no"], drop["round"],
                     drop["door"], len(skus))
    return found
