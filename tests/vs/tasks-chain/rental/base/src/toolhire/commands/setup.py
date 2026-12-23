"""init, groups, tools and closed days."""
from toolhire.rules import dates, money
from toolhire.store import rentals, tools


def init(args, conn, cfg):
    print("database ready")


def group_add(args, conn, cfg):
    print(tools.add_group(conn, args.name))


def tool_add(args, conn, cfg):
    tools.add(conn, args.code, args.name, args.group, money.parse(args.day), money.parse(args.week),
              money.parse(args.value))
    print(args.code)


def tool_list(args, conn, cfg):
    for tool in tools.listing(conn, args.group):
        print("%s  %s  %s  day %s  week %s" % (tool["code"], tool["name"], tool["group_name"],
                                               money.show(tool["day_cents"]), money.show(tool["week_cents"])))


def tool_retire(args, conn, cfg):
    tools.retire(conn, args.code)
    print("retired %s" % args.code)


def closed_add(args, conn, cfg):
    rentals.add_closed(conn, dates.parse(args.date), args.note)
    print("closed %s" % args.date)


def closed_list(args, conn, cfg):
    for row in rentals.closed_listing(conn):
        print("%s  %s" % (row["date"], row["note"]))


def register(sub):
    sub.add_parser("init", help="make or update the database").set_defaults(run=init, create=True)

    group = sub.add_parser("group", help="tool groups").add_subparsers(dest="action", required=True)
    add = group.add_parser("add")
    add.add_argument("name")
    add.set_defaults(run=group_add)

    tool = sub.add_parser("tool", help="tools").add_subparsers(dest="action", required=True)
    add = tool.add_parser("add")
    add.add_argument("code")
    add.add_argument("name")
    for flag in ("--group", "--day", "--week", "--value"):
        add.add_argument(flag, required=True)
    add.set_defaults(run=tool_add)
    listing = tool.add_parser("list")
    listing.add_argument("--group")
    listing.set_defaults(run=tool_list)
    retire = tool.add_parser("retire")
    retire.add_argument("code")
    retire.set_defaults(run=tool_retire)

    closed = sub.add_parser("closed", help="days the shop is closed").add_subparsers(dest="action", required=True)
    add = closed.add_parser("add")
    add.add_argument("date")
    add.add_argument("note")
    add.set_defaults(run=closed_add)
    closed.add_parser("list").set_defaults(run=closed_list)
