"""python3 -m checkout_api.bin_receipts --store FILE put --day 2026-01-31"""
import argparse
import sys

from checkout_api.bin_receipts import goods, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bin_receipts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("put", help="puts away what came in before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d receipts\n" % goods.put(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
