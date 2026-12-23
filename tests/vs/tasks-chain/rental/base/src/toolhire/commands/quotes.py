"""Quotes."""
from toolhire.rules import dates, layout, money
from toolhire.store import quotes


def quote_make(args, conn, cfg):
    number = quotes.make(conn, args.customer, args.tool, dates.parse(args.date), args.days)
    row = quotes.get(conn, number)
    print("quote %d: %s, holds until %s" % (number, money.show(row["price_cents"]), row["valid_until"]))


def letter(conn, cfg, quote_id):
    row = quotes.get(conn, quote_id)
    lines = [layout.heading("%s: quote %d" % (cfg.shop_name, row["id"])), "", row["customer_name"],
             row["street"] or "", row["town"] or "", "",
             "%s (%s) for %d day(s): %s" % (row["tool_name"], row["code"], row["days"], money.show(row["price_cents"])),
             "Made on %s, this price holds until %s." % (row["made"], row["valid_until"])]
    if row["withdrawn"]:
        lines.append("This quote was withdrawn.")
    lines.append("")
    lines.extend(layout.wrap("A quote does not book the tool. Late days are charged as our price list says."))
    return lines


def quote_show(args, conn, cfg):
    lines = letter(conn, cfg, args.quote)
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def quote_withdraw(args, conn, cfg):
    quotes.withdraw(conn, args.quote, args.why)
    print("withdrawn %d" % args.quote)


def quote_list(args, conn, cfg):
    rows = []
    for found in quotes.holding(conn, dates.parse(args.date)):
        row = quotes.get(conn, found["id"])
        rows.append((row["id"], row["customer_name"], row["code"], money.show(row["price_cents"]), row["valid_until"]))
    print(layout.table(("no", "customer", "tool", "price", "until"), rows, right=(0, 3)))


def register(sub):
    parser = sub.add_parser("quote", help="quote a price").add_subparsers(dest="action", required=True)
    make = parser.add_parser("make")
    make.add_argument("customer", type=int)
    make.add_argument("tool")
    make.add_argument("--date", required=True)
    make.add_argument("--days", type=int, required=True)
    make.set_defaults(run=quote_make)
    show = parser.add_parser("show")
    show.add_argument("quote", type=int)
    show.add_argument("--file")
    show.set_defaults(run=quote_show)
    withdraw = parser.add_parser("withdraw")
    withdraw.add_argument("quote", type=int)
    withdraw.add_argument("--why", required=True)
    withdraw.set_defaults(run=quote_withdraw)
    listing = parser.add_parser("list")
    listing.add_argument("--date", required=True)
    listing.set_defaults(run=quote_list)
