"""Commands for stock and stock counts."""
from ..documents import countsheet
from ..inventory import counts, listing, reorder


def show(conn, cfg, args):
    return listing.render_stock(conn, args.sku)


def movements(conn, cfg, args):
    return listing.render_movements(conn, args.sku)


def backorders(conn, cfg, args):
    return listing.render_backorders(conn)


def proposals(conn, cfg, args):
    return reorder.render(reorder.proposals(conn, cfg))


def count_start(conn, cfg, args):
    return str(counts.start(conn, args.date))


def count_set(conn, cfg, args):
    counts.set_counted(conn, args.count, args.sku, args.qty)
    return "%s counted %d" % (args.sku, args.qty)


def count_show(conn, cfg, args):
    return counts.render(conn, args.count)


def count_list(conn, cfg, args):
    return counts.render_list(counts.all_counts(conn))


def count_close(conn, cfg, args):
    return "booked %d differences" % counts.close(conn, args.count)


def count_sheet(conn, cfg, args):
    return countsheet.render(conn, cfg, args.count)
