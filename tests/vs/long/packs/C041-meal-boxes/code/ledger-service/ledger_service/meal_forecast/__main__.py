"""python3 -m ledger_service.meal_forecast --store FILE run --day 2026-02-03"""
import argparse
import sys

from ledger_service.meal_forecast import forecast, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_forecast")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the forecast from a day on")
    run.add_argument("--day", required=True)
    line = sub.add_parser("recipe", help="a line of the menu")
    for name in ("--box", "--sku", "--from-day"):
        line.add_argument(name, required=True)
    line.add_argument("--portions", type=int, required=True)
    line.add_argument("--packs", type=int, required=True)
    line.add_argument("--until-day")
    order = sub.add_parser("order", help="an order, as the app sends it on")
    for name in ("--id", "--box", "--day"):
        order.add_argument(name, required=True)
    order.add_argument("--portions", type=int, required=True)
    order.add_argument("--state", default="ok", choices=("ok", "cancelled"))
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        forecast.run(conn, args.day)
        out.write("done\n")
    elif args.command == "recipe":
        forecast.recipe(conn, args.box, args.portions, args.sku, args.packs, args.from_day, args.until_day)
    else:
        forecast.order(conn, args.id, args.box, args.portions, args.day, args.state)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
