"""python3 -m checkout_api.park_permits --store FILE check --day 2026-01-31"""
import argparse
import sys

from checkout_api.park_permits import check, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="park_permits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="the night run").add_argument("--day", required=True)
    sub.add_parser("send", help="Wednesday morning").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "check":
        out.write("%d objections\n" % len(check.run(conn, args.day)))
    else:
        out.write("%d sent\n" % len(check.send(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
