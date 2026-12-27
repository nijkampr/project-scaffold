"""python3 -m checkout_api.park_notices --store FILE match --day 2026-01-31"""
import argparse
import sys

from checkout_api.park_notices import match, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="park_notices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("match", help="the evening run").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d matched\n" % len(match.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
