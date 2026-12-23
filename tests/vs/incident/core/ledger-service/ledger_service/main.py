"""Entry point of a host."""
import logging
import os

from ledger_service import config

log = logging.getLogger("boot")


def version():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
    with open(path, encoding="utf-8") as handle:
        return handle.read().strip()


def start(overrides=None):
    settings = config.load(overrides)
    logging.basicConfig(level=settings["log.level"], format="%(levelname)s %(name)s: %(message)s")
    log.info("starting version=%s", version())
    return settings
