"""Commands that look back at returns."""
from ..returns import listing


def list_all(conn, cfg, args):
    return listing.render(listing.rows(conn, args.order))
