"""python3 -m checkout_api.deal_gifts --store FILE ask"""
import argparse
import sys

from checkout_api.deal_gifts import give, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deal_gifts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("ask", help="a gift code typed for an order")
    for name in ("--order", "--code", "--at"):
        one.add_argument(name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%s\n" % (give.ask(conn, args.order, args.code, args.at) or "nothing"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
