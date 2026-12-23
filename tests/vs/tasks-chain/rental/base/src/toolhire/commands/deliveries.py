"""Delivery runs and the sheet the driver takes along."""
from toolhire.rules import dates, layout
from toolhire.store import deliveries


def run_plan(args, conn, cfg):
    print(deliveries.plan(conn, dates.parse(args.date), args.driver))


def run_stop(args, conn, cfg):
    deliveries.add_stop(conn, args.run_id, args.rental, args.kind, args.note)
    print("stops: %d" % len(deliveries.stops(conn, args.run_id)))


def run_first(args, conn, cfg):
    deliveries.move_first(conn, args.run_id, args.rental)
    print("first: %d" % args.rental)


def run_done(args, conn, cfg):
    deliveries.done(conn, args.run_id, args.rental)
    print("done: %d" % args.rental)


def sheet(conn, cfg, run_id):
    run = deliveries.get(conn, run_id)
    lines = [layout.heading("%s: run of %s, %s" % (cfg.shop_name, run["driver_name"], run["date"]))]
    for number, stop in enumerate(deliveries.stops(conn, run_id), 1):
        lines.append("")
        lines.append("%d. %s %s (%s) %s" % (number, stop["kind"], stop["code"], stop["tool_name"],
                                            "[done]" if stop["done"] else ""))
        lines.append("   %s, %s, %s" % (stop["customer_name"], stop["street"] or "-", stop["town"] or "-"))
        lines.append("   phone: %s" % (stop["phone"] or "-"))
        lines.extend("   %s" % line for line in layout.wrap(stop["note"], 60))
    return lines


def run_sheet(args, conn, cfg):
    lines = sheet(conn, cfg, args.run_id)
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def run_list(args, conn, cfg):
    for run in deliveries.on_day(conn, dates.parse(args.date)):
        stops = deliveries.stops(conn, run["id"])
        print("%d  %s  %d stops, %d done" % (run["id"], run["driver_name"], len(stops), sum(s["done"] for s in stops)))


def register(sub):
    parser = sub.add_parser("run", help="delivery runs").add_subparsers(dest="action", required=True)
    plan = parser.add_parser("plan")
    plan.add_argument("driver", type=int)
    plan.add_argument("--date", required=True)
    plan.set_defaults(run=run_plan)
    stop = parser.add_parser("stop")
    stop.add_argument("run_id", type=int, metavar="run")
    stop.add_argument("rental", type=int)
    stop.add_argument("--kind", choices=deliveries.KINDS, default="bring")
    stop.add_argument("--note", default="")
    stop.set_defaults(run=run_stop)
    for action, handler in (("first", run_first), ("done", run_done)):
        one = parser.add_parser(action)
        one.add_argument("run_id", type=int, metavar="run")
        one.add_argument("rental", type=int)
        one.set_defaults(run=handler)
    sheet_parser = parser.add_parser("sheet")
    sheet_parser.add_argument("run_id", type=int, metavar="run")
    sheet_parser.add_argument("--file")
    sheet_parser.set_defaults(run=run_sheet)
    listing = parser.add_parser("list")
    listing.add_argument("--date", required=True)
    listing.set_defaults(run=run_list)
