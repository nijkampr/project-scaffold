"""Entry point of a queue host."""
import logging
import os

from settlement_worker import config, consumer, db

log = logging.getLogger("boot")


def version():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
    with open(path, encoding="utf-8") as handle:
        return handle.read().strip()


def run(queue, overrides=None, path="worker.db"):
    settings = config.load(overrides)
    logging.basicConfig(level=settings["log.level"], format="%(levelname)s %(name)s: %(message)s")
    conn = db.connect(path)
    log.info("starting version=%s", version())
    for raw, received_at in queue:
        consumer.handle(conn, raw, settings, received_at)
        conn.commit()
