"""Tool sheets."""
from toolhire.rules import layout
from toolhire.store import specs


def spec_set(args, conn, cfg):
    specs.set_values(conn, args.tool, weight_grams=args.weight_grams, power=args.power, watts=args.watts,
                     noise_db=args.noise_db, size=args.size)
    print("noted %s" % args.tool)


def spec_warn(args, conn, cfg):
    print(specs.warn(conn, args.tool, args.text))


def spec_unwarn(args, conn, cfg):
    specs.unwarn(conn, args.warning)
    print("withdrawn %d" % args.warning)


def spec_sheet(args, conn, cfg):
    lines = specs.sheet(conn, args.tool)
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def register(sub):
    parser = sub.add_parser("sheet", help="tool sheets").add_subparsers(dest="action", required=True)
    one = parser.add_parser("set")
    one.add_argument("tool")
    one.add_argument("--weight-grams", type=int)
    one.add_argument("--power", choices=specs.POWER)
    one.add_argument("--watts", type=int)
    one.add_argument("--noise-db", type=int)
    one.add_argument("--size")
    one.set_defaults(run=spec_set)
    warn = parser.add_parser("warn")
    warn.add_argument("tool")
    warn.add_argument("text")
    warn.set_defaults(run=spec_warn)
    unwarn = parser.add_parser("unwarn")
    unwarn.add_argument("warning", type=int)
    unwarn.set_defaults(run=spec_unwarn)
    show = parser.add_parser("show")
    show.add_argument("tool")
    show.add_argument("--file")
    show.set_defaults(run=spec_sheet)
