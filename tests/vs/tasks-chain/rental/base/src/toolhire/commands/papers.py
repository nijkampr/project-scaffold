"""Papers for the shop wall and the shelves: the price list and the labels on the tools."""
from toolhire.rules import dates, layout, money
from toolhire.store import tools


def price_list(conn, cfg, day, group_name=None):
    lines = [layout.heading("%s: prices on %s" % (cfg.shop_name, day.isoformat()))]
    by_group = {}
    for tool in tools.listing(conn, group_name):
        by_group.setdefault(tool["group_name"], []).append(tool)
    for name in sorted(by_group):
        rows = [(tool["code"], tool["name"], money.show(tool["day_cents"]), money.show(tool["week_cents"]))
                for tool in by_group[name]]
        lines.extend(["", name, layout.table(("code", "tool", "a day", "a week"), rows, right=(2, 3))])
    lines.append("")
    lines.extend(layout.wrap("A day counts from the moment the tool goes out. Late days cost %d%% of the day price."
                             % cfg.late_percent))
    return lines


def labels(conn, cfg, codes):
    """One block per tool, for the label printer: 32 characters wide."""
    chosen = [tools.get(conn, code) for code in codes] if codes else tools.listing(conn)
    lines = []
    for tool in chosen:
        lines.append(cfg.shop_name[:32])
        lines.append(tool["code"])
        lines.extend(layout.wrap(tool["name"], 32)[:2])
        lines.append("-" * 32)
    return lines


def print_prices(args, conn, cfg):
    lines = price_list(conn, cfg, dates.parse(args.date), args.group)
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def print_labels(args, conn, cfg):
    lines = labels(conn, cfg, args.tools)
    layout.write_page(args.file, lines)
    print("written %s" % args.file)


def register(sub):
    parser = sub.add_parser("print", help="price list and labels").add_subparsers(dest="action", required=True)
    prices = parser.add_parser("prices")
    prices.add_argument("--date", required=True)
    prices.add_argument("--group")
    prices.add_argument("--file")
    prices.set_defaults(run=print_prices)
    label = parser.add_parser("labels")
    label.add_argument("file")
    label.add_argument("tools", nargs="*")
    label.set_defaults(run=print_labels)
