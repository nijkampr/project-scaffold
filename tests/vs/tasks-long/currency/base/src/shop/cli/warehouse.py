"""Commands for the papers of the warehouse."""
from ..documents import delivery, labels, picklist


def delivery_note(conn, cfg, args):
    return delivery.render(conn, cfg, args.order)


def address_labels(conn, cfg, args):
    return labels.render(conn, cfg, args.order, args.boxes)


def pick_list(conn, cfg, args):
    return picklist.render(conn, cfg, args.date)
