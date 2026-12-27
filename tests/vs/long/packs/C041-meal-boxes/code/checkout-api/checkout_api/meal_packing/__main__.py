"""python3 -m checkout_api.meal_packing --store FILE plan --day 2026-02-03"""
import argparse
import datetime
import sys

from checkout_api.meal_packing import intake, pick, store


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_packing")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="the pick list of a day")
    plan.add_argument("--day", required=True)
    line = sub.add_parser("recipe", help="a line of the menu")
    for name in ("--box", "--sku", "--from-day"):
        line.add_argument(name, required=True)
    line.add_argument("--portions", type=int, required=True)
    line.add_argument("--packs", type=int, required=True)
    line.add_argument("--until-day")
    product = sub.add_parser("product", help="an article the hall has")
    product.add_argument("--sku", required=True)
    product.add_argument("--name", required=True)
    order = sub.add_parser("order", help="an order, as the app sends it on")
    for name in ("--id", "--box", "--day"):
        order.add_argument(name, required=True)
    order.add_argument("--portions", type=int, required=True)
    order.add_argument("--state", default="ok", choices=("ok", "cancelled"))
    miss = sub.add_parser("miss", help="the picker found nothing")
    for name in ("--order", "--name", "--day"):
        miss.add_argument(name, required=True)
    count = sub.add_parser("count", help="a count of the shelf")
    count.add_argument("--sku", required=True)
    count.add_argument("--packs", type=int, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "plan":
        out.write("%d orders\n" % pick.plan(conn, args.day, now()))
    elif args.command == "recipe":
        intake.recipe(conn, args.box, args.portions, args.sku, args.packs, args.from_day, args.until_day)
    elif args.command == "product":
        intake.product(conn, args.sku, args.name)
    elif args.command == "order":
        intake.order(conn, args.id, args.box, args.portions, args.day, args.state)
    elif args.command == "miss":
        out.write("%s\n" % (pick.miss(conn, args.order, args.name, args.day, now()) or "nothing to take back"))
    else:
        out.write("difference %d\n" % pick.count(conn, args.sku, args.packs, now()))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
