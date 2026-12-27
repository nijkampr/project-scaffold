"""python3 -m settlement_worker.meal_shares --store FILE run --day 2026-02-03"""
import argparse
import datetime
import sys

from settlement_worker.meal_shares import intake, share, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_shares")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the shares of the orders of a day")
    run.add_argument("--day", required=True)
    line = sub.add_parser("recipe", help="a line of the menu")
    for name in ("--box", "--sku", "--from-day"):
        line.add_argument(name, required=True)
    line.add_argument("--portions", type=int, required=True)
    line.add_argument("--packs", type=int, required=True)
    line.add_argument("--until-day")
    product = sub.add_parser("product", help="an article, who delivers it and what it costs us")
    for name in ("--sku", "--name", "--supplier"):
        product.add_argument(name, required=True)
    product.add_argument("--cost-cents", type=int, required=True)
    order = sub.add_parser("order", help="an order, as the app sends it on")
    for name in ("--id", "--box", "--day"):
        order.add_argument(name, required=True)
    order.add_argument("--portions", type=int, required=True)
    order.add_argument("--state", default="ok", choices=("ok", "cancelled"))
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        out.write("%d shares\n" % len(share.run(conn, args.day, today)))
    elif args.command == "recipe":
        intake.recipe(conn, args.box, args.portions, args.sku, args.packs, args.from_day, args.until_day)
    elif args.command == "product":
        intake.product(conn, args.sku, args.name, args.supplier, args.cost_cents)
    else:
        intake.order(conn, args.id, args.box, args.portions, args.day, args.state)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
