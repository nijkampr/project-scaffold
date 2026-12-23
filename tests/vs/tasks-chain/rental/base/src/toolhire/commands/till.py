"""The till."""
import csv

from toolhire.errors import HireError
from toolhire.rules import cash, dates, layout, money
from toolhire.store import till


def _amount(text):
    """An amount that may be below zero, for corrections."""
    if text.startswith("-"):
        return -money.parse(text[1:])
    return money.parse(text)


def till_entry(args, conn, cfg):
    cents = _amount(args.amount)
    print(till.enter(conn, args.kind, cents, dates.parse(args.date), args.note))


def till_show(args, conn, cfg):
    day = dates.parse(args.date)
    rows = [(row["date"], row["kind"], money.show(cash.signed(row["kind"], row["cents"])), row["note"])
            for row in till.since_close(conn) if row["date"] <= day.isoformat()]
    print(layout.table(("date", "kind", "amount", "note"), rows, right=(2,)))
    print("should hold: %s" % money.show(till.should_hold(conn, day)))


def till_close(args, conn, cfg):
    if (args.counted is None) == (not args.pieces):
        raise HireError("give either --counted or --pieces")
    if args.counted is not None:
        counted = money.parse(args.counted)
    else:
        counted = cash.count_total(cash.parse_pieces(args.pieces))
    difference = till.close(conn, dates.parse(args.date), counted)
    print("counted %s, %s by %s" % (money.show(counted), cash.verdict(difference), money.show(abs(difference))))


def till_export(args, conn, cfg):
    """The closings of a period for the bookkeeper."""
    rows = till.closings(conn, dates.parse(args.from_date), dates.parse(args.to))
    with open(args.file, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "expected_cents", "counted_cents", "difference_cents"])
        for row in rows:
            writer.writerow([row["date"], row["expected_cents"], row["counted_cents"],
                             row["counted_cents"] - row["expected_cents"]])
    print("written %d closings to %s" % (len(rows), args.file))


def register(sub):
    parser = sub.add_parser("till", help="cash in the till").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("kind", choices=cash.KINDS)
    add.add_argument("amount")
    add.add_argument("--date", required=True)
    add.add_argument("--note", default="")
    add.set_defaults(run=till_entry)
    show = parser.add_parser("show")
    show.add_argument("--date", required=True)
    show.set_defaults(run=till_show)
    close = parser.add_parser("close")
    close.add_argument("--date", required=True)
    close.add_argument("--counted")
    close.add_argument("--pieces", nargs="+")
    close.set_defaults(run=till_close)
    export = parser.add_parser("export")
    export.add_argument("file")
    export.add_argument("--from", dest="from_date", required=True)
    export.add_argument("--to", required=True)
    export.set_defaults(run=till_export)
