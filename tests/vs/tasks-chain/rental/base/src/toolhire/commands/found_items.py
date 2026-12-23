"""Found things."""
from toolhire.rules import dates, layout
from toolhire.store import found_items


def item_add(args, conn, cfg):
    print(found_items.found(conn, args.rental, args.what, dates.parse(args.date)))


def item_settle(args, conn, cfg):
    found_items.settle(conn, args.item, args.outcome, dates.parse(args.date))
    print("settled %d" % args.item)


def item_list(args, conn, cfg):
    rows = [(row["id"], row["date"], row["customer_name"], row["what"], found_items.keep_until(row).isoformat())
            for row in found_items.waiting(conn)]
    print(layout.table(("no", "found", "customer", "what", "keep until"), rows, right=(0,)) if rows else "nothing kept")


def register(sub):
    parser = sub.add_parser("found", help="things left behind").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("rental", type=int)
    add.add_argument("what")
    add.add_argument("--date", required=True)
    add.set_defaults(run=item_add)
    settle = parser.add_parser("settle")
    settle.add_argument("item", type=int)
    settle.add_argument("outcome", choices=found_items.OUTCOMES)
    settle.add_argument("--date", required=True)
    settle.set_defaults(run=item_settle)
    parser.add_parser("list").set_defaults(run=item_list)
