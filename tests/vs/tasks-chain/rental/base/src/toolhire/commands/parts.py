"""Suppliers and spare parts."""
from toolhire.rules import dates, layout, money
from toolhire.store import parts, suppliers


def supplier_add(args, conn, cfg):
    print(suppliers.add(conn, args.name, args.town, args.email, args.phone, args.lead_days))


def supplier_list(args, conn, cfg):
    rows = [(row["id"], row["name"], row["town"] or "-", row["lead_days"], "" if row["active"] else "not used")
            for row in suppliers.listing(conn, args.all)]
    print(layout.table(("no", "name", "town", "days", ""), rows, right=(0, 3)))


def supplier_show(args, conn, cfg):
    row = suppliers.get(conn, args.supplier)
    for key in ("name", "town", "email", "phone"):
        print("%s: %s" % (key, row[key] or "-"))
    print("delivery time: %d days" % row["lead_days"])


def supplier_change(args, conn, cfg):
    suppliers.change(conn, args.supplier, args.town, args.email, args.phone, args.lead_days)
    print("changed %d" % args.supplier)


def supplier_drop(args, conn, cfg):
    suppliers.drop(conn, args.supplier)
    print("dropped %d" % args.supplier)


def part_add(args, conn, cfg):
    parts.add(conn, args.code, args.name, args.supplier, money.parse(args.cost), args.reorder, args.size)
    print(args.code.upper())


def part_list(args, conn, cfg):
    rows = [(part["code"], part["name"], part["supplier_name"], parts.on_hand(conn, part["id"]),
             money.show(part["cost_cents"])) for part in parts.listing(conn, args.supplier)]
    print(layout.table(("code", "name", "supplier", "on hand", "cost"), rows, right=(3, 4)))
    print("value on the shelf: %s" % money.show(parts.shelf_value(conn)))


def part_move(args, conn, cfg):
    count = args.count if args.action == "in" else -args.count
    reason = "received" if args.action == "in" else args.why
    parts.move(conn, args.code, count, reason, dates.parse(args.date), args.note)
    print("on hand: %d" % parts.on_hand(conn, parts.get(conn, args.code)["id"]))


def part_count(args, conn, cfg):
    difference = parts.counted(conn, args.code, args.count, dates.parse(args.date))
    print("difference: %+d" % difference)


def part_history(args, conn, cfg):
    rows = [(row["date"], "%+d" % row["count"], row["reason"], row["note"]) for row in parts.moves(conn, args.code)]
    print(layout.table(("date", "count", "why", "note"), rows, right=(1,)))


def part_reorder(args, conn, cfg):
    rows = [(part["code"], part["supplier_name"], have, coming, wanted)
            for part, have, coming, wanted in parts.shortages(conn, args.supplier)]
    if not rows:
        print("nothing to order")
        return
    print(layout.table(("code", "supplier", "on hand", "on order", "order"), rows, right=(2, 3, 4)))


def register(sub):
    supplier = sub.add_parser("supplier", help="suppliers of parts").add_subparsers(dest="action", required=True)
    add = supplier.add_parser("add")
    add.add_argument("name")
    for flag in ("--town", "--email", "--phone"):
        add.add_argument(flag)
    add.add_argument("--lead-days", type=int, default=7)
    add.set_defaults(run=supplier_add)
    listing = supplier.add_parser("list")
    listing.add_argument("--all", action="store_true")
    listing.set_defaults(run=supplier_list)
    show = supplier.add_parser("show")
    show.add_argument("supplier", type=int)
    show.set_defaults(run=supplier_show)
    change = supplier.add_parser("change")
    change.add_argument("supplier", type=int)
    for flag in ("--town", "--email", "--phone"):
        change.add_argument(flag)
    change.add_argument("--lead-days", type=int)
    change.set_defaults(run=supplier_change)
    drop = supplier.add_parser("drop")
    drop.add_argument("supplier", type=int)
    drop.set_defaults(run=supplier_drop)

    part = sub.add_parser("part", help="spare parts").add_subparsers(dest="action", required=True)
    add = part.add_parser("add")
    add.add_argument("code")
    add.add_argument("name")
    add.add_argument("--supplier", type=int, required=True)
    add.add_argument("--cost", required=True)
    add.add_argument("--reorder", type=int, default=0)
    add.add_argument("--size", type=int, default=1)
    add.set_defaults(run=part_add)
    listing = part.add_parser("list")
    listing.add_argument("--supplier", type=int)
    listing.set_defaults(run=part_list)
    for action in ("in", "out"):
        move = part.add_parser(action)
        move.add_argument("code")
        move.add_argument("count", type=int)
        move.add_argument("--date", required=True)
        move.add_argument("--note", default="")
        if action == "out":
            move.add_argument("--why", choices=("used", "lost"), default="used")
        move.set_defaults(run=part_move)
    count = part.add_parser("count")
    count.add_argument("code")
    count.add_argument("count", type=int)
    count.add_argument("--date", required=True)
    count.set_defaults(run=part_count)
    history = part.add_parser("history")
    history.add_argument("code")
    history.set_defaults(run=part_history)
    reorder = part.add_parser("reorder")
    reorder.add_argument("--supplier", type=int)
    reorder.set_defaults(run=part_reorder)
