"""The month in figures, for the owner."""
from toolhire.rules import layout, money
from toolhire.store import figures


def month(args, conn, cfg):
    first, last = figures.month_of(args.month)
    rows = [(what, money.show(cents)) for what, cents in figures.of_month(conn, first, last)]
    lines = [layout.heading("%s: back office, %s" % (cfg.shop_name, args.month)),
             layout.table(("", "amount"), rows, right=(1,))]
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def register(sub):
    parser = sub.add_parser("figures", help="what the back office cost in a month")
    parser.add_argument("month")
    parser.add_argument("--file")
    parser.set_defaults(run=month)
