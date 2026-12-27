"""python3 -m checkout_api.give_ups --store FILE cancel --order TC10000001"""
import argparse
import sys

from checkout_api.give_ups import offer, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="give_ups")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("cancel", help="an order that was called off by phone").add_argument("--order", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    offer.cancel(conn, args.order)
    out.write("cancelled %s\n" % args.order)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
