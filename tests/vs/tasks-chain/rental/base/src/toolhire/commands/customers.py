"""Customer commands."""
from toolhire.store import customers


def customer_add(args, conn, cfg):
    print(customers.add(conn, args.name, args.street, args.town, args.email, args.phone))


def customer_list(args, conn, cfg):
    for row in customers.listing(conn):
        print("%d  %s  %s%s" % (row["id"], row["name"], row["town"] or "-", "  (blocked)" if row["blocked"] else ""))


def customer_show(args, conn, cfg):
    row = customers.get(conn, args.customer)
    for key in ("name", "street", "town", "email", "phone"):
        print("%s: %s" % (key, row[key] or "-"))


def customer_block(args, conn, cfg):
    customers.set_blocked(conn, args.customer, args.action == "block")
    print("%sed %d" % (args.action, args.customer))


def register(sub):
    customer = sub.add_parser("customer", help="customers").add_subparsers(dest="action", required=True)
    add = customer.add_parser("add")
    add.add_argument("name")
    for flag in ("--street", "--town", "--email", "--phone"):
        add.add_argument(flag)
    add.set_defaults(run=customer_add)
    customer.add_parser("list").set_defaults(run=customer_list)
    show = customer.add_parser("show")
    show.add_argument("customer", type=int)
    show.set_defaults(run=customer_show)
    for action in ("block", "unblock"):
        parser = customer.add_parser(action)
        parser.add_argument("customer", type=int)
        parser.set_defaults(run=customer_block)
