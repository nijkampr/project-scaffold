"""python3 -m checkout_api.weigh_estimates --store FILE show --order TW1"""
import argparse
import sys

from checkout_api.weigh_estimates import store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_estimates")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show", help="the lines of an order and what was charged for them").add_argument("--order", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for row in conn.execute("SELECT l.id, l.product, e.grams, e.cents, e.at FROM lines l JOIN estimates e ON e.line = l.id "
                            "WHERE l.order_no = ? ORDER BY l.id, e.at", (args.order,)):
        out.write("%s %s %d g %d cents %s\n" % tuple(row))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
