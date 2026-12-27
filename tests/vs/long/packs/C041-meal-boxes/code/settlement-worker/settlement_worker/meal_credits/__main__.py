"""python3 -m settlement_worker.meal_credits --store FILE run --day 2026-02-03"""
import argparse
import sys

from settlement_worker.meal_credits import credit, intake, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_credits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "the credits of the misses up to a day"), ("pay", "the transfer of a day")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    line = sub.add_parser("recipe", help="a line of the menu")
    for name in ("--box", "--sku", "--from-day"):
        line.add_argument(name, required=True)
    line.add_argument("--portions", type=int, required=True)
    line.add_argument("--packs", type=int, required=True)
    line.add_argument("--until-day")
    product = sub.add_parser("product", help="an article and what the shelf asks")
    for name in ("--sku", "--name"):
        product.add_argument(name, required=True)
    product.add_argument("--shelf-cents", type=int, required=True)
    miss = sub.add_parser("miss", help="the handheld says an ingredient was not there")
    for name in ("--order", "--box", "--day", "--name"):
        miss.add_argument(name, required=True)
    miss.add_argument("--portions", type=int, required=True)
    miss.add_argument("--packs", type=int, required=True)
    miss.add_argument("--sku")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d credits\n" % len(credit.run(conn, args.day)))
    elif args.command == "pay":
        out.write("%d paid\n" % credit.pay(conn, args.day))
    elif args.command == "recipe":
        intake.recipe(conn, args.box, args.portions, args.sku, args.packs, args.from_day, args.until_day)
    elif args.command == "product":
        intake.product(conn, args.sku, args.name, args.shelf_cents)
    else:
        intake.miss(conn, args.order, args.box, args.portions, args.day, args.name, args.packs, args.sku)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
