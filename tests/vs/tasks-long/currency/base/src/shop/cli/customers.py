"""Commands for customer records and their addresses."""
from ..customers import addresses, contacts, customers, importing, listing
from ..money import parse_amount


def show(conn, cfg, args):
    return listing.render_customer(conn, args.customer)


def list_all(conn, cfg, args):
    return listing.render_list(conn, args.blocked)


def edit(conn, cfg, args):
    limit = None if args.limit is None else parse_amount(args.limit)
    contacts.edit(conn, args.customer, name=args.name, contact=args.contact,
                  email=args.email, phone=args.phone, limit_cents=limit)
    return "changed customer %d" % args.customer


def block(conn, cfg, args):
    customers.block(conn, args.customer, args.reason)
    return "blocked customer %d" % args.customer


def unblock(conn, cfg, args):
    customers.unblock(conn, args.customer)
    return "unblocked customer %d" % args.customer


def address_add(conn, cfg, args):
    return str(addresses.add(conn, args.customer, args.street, args.city, args.country))


def address_list(conn, cfg, args):
    return listing.render_addresses(conn, args.customer)


def address_remove(conn, cfg, args):
    addresses.remove(conn, args.address)
    return "removed address %d" % args.address


def import_csv(conn, cfg, args):
    return "added %d" % importing.load(conn, args.path)
