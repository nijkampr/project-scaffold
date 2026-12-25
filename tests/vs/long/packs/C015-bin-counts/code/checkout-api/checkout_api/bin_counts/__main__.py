"""python3 -m checkout_api.bin_counts --store FILE close --day 2026-01-31"""
import argparse
import sys

from checkout_api.bin_counts import close, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bin_counts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("close", help="the close of the lines of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d lines closed\n" % len(close.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
