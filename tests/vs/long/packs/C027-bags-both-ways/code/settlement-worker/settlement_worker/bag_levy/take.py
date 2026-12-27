"""The lists of the benches and the deliveries of the vans."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """{type: packed, order, hall, bags, at} or {type: delivered, order, at}. Only paper bags pay a levy."""
    with conn:
        if message["type"] == "delivered":
            log.info("delivery noted order=%s", message["order"])
            conn.execute("UPDATE packs SET delivered = 1 WHERE order_no = ?", (message["order"],))
            return
        paper = {kind: count for kind, count in message["bags"].items() if kind.startswith("paper") and count}
        log.info("list noted order=%s hall=%s paper=%d", message["order"], message["hall"], sum(paper.values()))
        for kind, count in sorted(paper.items()):
            conn.execute("INSERT OR IGNORE INTO packs VALUES (?, ?, ?, ?, ?, 0)", (
                message["order"], message["hall"], kind, count, message["at"][:10]))
