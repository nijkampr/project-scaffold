"""Accessories that go along with a tool."""
from toolhire.rules import layout
from toolhire.store import accessories


def accessory_add(args, conn, cfg):
    accessories.add(conn, args.code, args.name, args.group, args.owned)
    print(args.code.upper())


def accessory_list(args, conn, cfg):
    rows = [(row["code"], row["name"], row["group_name"], row["owned"], accessories.lent(conn, row["id"]))
            for row in accessories.listing(conn)]
    print(layout.table(("code", "name", "group", "owned", "lent"), rows, right=(3, 4)))


def accessory_lend(args, conn, cfg):
    accessories.lend(conn, args.rental, args.code, args.count)
    print("lent %d %s" % (args.count, args.code.upper()))


def accessory_back(args, conn, cfg):
    accessories.take_back(conn, args.rental, args.code, args.count)
    print("back %d %s" % (args.count, args.code.upper()))


def accessory_lost(args, conn, cfg):
    accessories.write_off(conn, args.rental, args.code, args.count)
    print("written off %d %s" % (args.count, args.code.upper()))


def accessory_missing(args, conn, cfg):
    rows = [(row["rental_id"], row["code"], row["name"], row["open_count"]) for row in accessories.missing(conn)]
    if not rows:
        print("nothing is missing")
        return
    print(layout.table(("rental", "code", "name", "count"), rows, right=(0, 3)))


def register(sub):
    parser = sub.add_parser("accessory", help="bits, blades and hoses").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("code")
    add.add_argument("name")
    add.add_argument("--group", required=True)
    add.add_argument("--owned", type=int, required=True)
    add.set_defaults(run=accessory_add)
    parser.add_parser("list").set_defaults(run=accessory_list)
    for action, handler in (("lend", accessory_lend), ("back", accessory_back), ("lost", accessory_lost)):
        one = parser.add_parser(action)
        one.add_argument("rental", type=int)
        one.add_argument("code")
        one.add_argument("--count", type=int, default=1)
        one.set_defaults(run=handler)
    parser.add_parser("missing").set_defaults(run=accessory_missing)
