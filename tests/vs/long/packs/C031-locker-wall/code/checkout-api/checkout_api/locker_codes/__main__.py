"""python3 -m checkout_api.locker_codes --store FILE expire --day 2026-01-31"""
import argparse
import sys

from checkout_api.locker_codes import expire, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="locker_codes")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("expire", help="what ran out of time before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d expired\n" % expire.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
