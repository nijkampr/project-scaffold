"""python3 -m checkout_api.meal_cards --store FILE run --day 2026-02-03"""
import argparse
import sys

from checkout_api.meal_cards import cards, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_cards")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the cards of a day")
    run.add_argument("--day", required=True)
    line = sub.add_parser("recipe", help="a line of the menu")
    for name in ("--box", "--sku", "--from-day"):
        line.add_argument(name, required=True)
    line.add_argument("--portions", type=int, required=True)
    line.add_argument("--packs", type=int, required=True)
    line.add_argument("--until-day")
    product = sub.add_parser("product", help="an article and what it warns for")
    for name in ("--sku", "--name", "--allergen"):
        product.add_argument(name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d cards\n" % cards.run(conn, args.day))
    elif args.command == "recipe":
        cards.recipe(conn, args.box, args.portions, args.sku, args.packs, args.from_day, args.until_day)
    else:
        cards.product(conn, args.sku, args.name, args.allergen)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
