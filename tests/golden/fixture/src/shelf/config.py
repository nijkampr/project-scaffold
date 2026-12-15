"""Settings, read from the environment."""
import os

DEFAULT_PAGE_SIZE = 20


def db_path():
    return os.environ.get("SHELF_DB_PATH", "shelf.db")


def page_size():
    raw = os.environ.get("SHELF_PAGE_SIZE", str(DEFAULT_PAGE_SIZE))
    return int(raw)


def log_level():
    return os.environ.get("SHELF_LOG_LEVEL", "WARNING")
