"""Counting the tools."""
from toolhire.rules import dates, layout
from toolhire.store import stocktakes


def _report(missing, unexpected):
    lines = ["missing: %d" % len(missing)]
    lines += ["  %s  %s" % (tool["code"], tool["name"]) for tool in missing]
    lines.append("in the shop but booked as out: %d" % len(unexpected))
    lines += ["  %s  %s" % (tool["code"], tool["name"]) for tool in unexpected]
    return lines


def take_start(args, conn, cfg):
    print(stocktakes.start(conn, dates.parse(args.date), args.by))


def take_scan(args, conn, cfg):
    for code in args.tools:
        stocktakes.scan(conn, code, args.place)
    print("scanned %d" % len(args.tools))


def take_status(args, conn, cfg):
    take = stocktakes.require_current(conn)
    print("\n".join(_report(*stocktakes.outcome(conn, take["id"]))))


def take_finish(args, conn, cfg):
    print("\n".join(_report(*stocktakes.finish(conn, dates.parse(args.date)))))


def take_list(args, conn, cfg):
    rows = [(row["id"], row["started"], row["finished"] or "-", row["counted_by"], row["scans"])
            for row in stocktakes.listing(conn)]
    print(layout.table(("no", "started", "finished", "by", "scans"), rows, right=(0, 4)))


def register(sub):
    parser = sub.add_parser("stocktake", help="count the tools").add_subparsers(dest="action", required=True)
    start = parser.add_parser("start")
    start.add_argument("--date", required=True)
    start.add_argument("--by", required=True)
    start.set_defaults(run=take_start)
    scan = parser.add_parser("scan")
    scan.add_argument("tools", nargs="+")
    scan.add_argument("--place", default="")
    scan.set_defaults(run=take_scan)
    parser.add_parser("status").set_defaults(run=take_status)
    finish = parser.add_parser("finish")
    finish.add_argument("--date", required=True)
    finish.set_defaults(run=take_finish)
    parser.add_parser("list").set_defaults(run=take_list)
