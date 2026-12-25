"""python3 -m ledger_service.route_green --store FILE count"""
import argparse
import sys

from ledger_service.route_green import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_green")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("count", help="the rounds read by a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d rounds\n" % count.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
