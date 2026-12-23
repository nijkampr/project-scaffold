"""Ordering parts and receiving them."""
from toolhire.rules import dates, layout, money
from toolhire.store import parts, purchases, suppliers


def order_new(args, conn, cfg):
    print(purchases.new(conn, args.supplier, dates.parse(args.date)))


def order_line(args, conn, cfg):
    purchases.add_line(conn, args.order, args.code, args.count)
    print("total: %s" % money.show(purchases.total(conn, args.order)))


def order_fill(args, conn, cfg):
    """A new order for everything that is short at one supplier."""
    short = parts.shortages(conn, args.supplier)
    if not short:
        print("nothing to order at %s" % suppliers.get(conn, args.supplier)["name"])
        return
    order = purchases.new(conn, args.supplier, dates.parse(args.date))
    for part, _, _, wanted in short:
        purchases.add_line(conn, order, part["code"], wanted)
    print(order)


def order_send(args, conn, cfg):
    due = purchases.send(conn, args.order, dates.parse(args.date))
    print("expected: %s" % due.isoformat())


def order_receive(args, conn, cfg):
    purchases.receive(conn, args.order, args.code, args.count, dates.parse(args.date))
    print(purchases.get(conn, args.order)["state"])


def order_cancel(args, conn, cfg):
    purchases.cancel(conn, args.order)
    print("cancelled %d" % args.order)


def order_list(args, conn, cfg):
    rows = [(row["id"], row["supplier_name"], row["made"], row["state"], money.show(purchases.total(conn, row["id"])))
            for row in purchases.listing(conn, args.state)]
    print(layout.table(("no", "supplier", "made", "state", "total"), rows, right=(0, 4)))


def order_late(args, conn, cfg):
    for order in purchases.overdue(conn, dates.parse(args.date)):
        print("%d  %s  expected %s" % (order["id"], order["supplier_name"], order["expected"]))


def sheet(conn, cfg, order_id):
    """The order as it goes to the supplier."""
    order = purchases.get(conn, order_id)
    rows = [(line["code"], line["part_name"], line["count"], money.show(line["cost_cents"]),
             money.show(line["count"] * line["cost_cents"])) for line in purchases.lines(conn, order_id)]
    return [layout.heading("%s: purchase order %d" % (cfg.shop_name, order["id"])),
            "to: %s" % order["supplier_name"], "date: %s" % (order["sent"] or order["made"]), "",
            layout.table(("code", "part", "count", "each", "amount"), rows, right=(2, 3, 4)), "",
            "total: %s" % money.show(purchases.total(conn, order_id))]


def order_show(args, conn, cfg):
    lines = sheet(conn, cfg, args.order)
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def register(sub):
    order = sub.add_parser("order", help="orders at suppliers").add_subparsers(dest="action", required=True)
    for action, run in (("new", order_new), ("fill", order_fill)):
        parser = order.add_parser(action)
        parser.add_argument("supplier", type=int)
        parser.add_argument("--date", required=True)
        parser.set_defaults(run=run)
    line = order.add_parser("line")
    line.add_argument("order", type=int)
    line.add_argument("code")
    line.add_argument("count", type=int)
    line.set_defaults(run=order_line)
    send = order.add_parser("send")
    send.add_argument("order", type=int)
    send.add_argument("--date", required=True)
    send.set_defaults(run=order_send)
    receive = order.add_parser("receive")
    receive.add_argument("order", type=int)
    receive.add_argument("code")
    receive.add_argument("count", type=int)
    receive.add_argument("--date", required=True)
    receive.set_defaults(run=order_receive)
    cancel = order.add_parser("cancel")
    cancel.add_argument("order", type=int)
    cancel.set_defaults(run=order_cancel)
    listing = order.add_parser("list")
    listing.add_argument("--state", choices=("open", "sent", "complete", "cancelled"))
    listing.set_defaults(run=order_list)
    late = order.add_parser("late")
    late.add_argument("--date", required=True)
    late.set_defaults(run=order_late)
    show = order.add_parser("show")
    show.add_argument("order", type=int)
    show.add_argument("--file")
    show.set_defaults(run=order_show)
