"""python3 -m checkout_api.locker_extend --store FILE add --parcel LP-1 --hours 24 --who NAME --at 2026-01-31T10:00:00Z"""
import argparse
import sys

from checkout_api.locker_extend import extend, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="locker_extend")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="a longer time for one parcel")
    add.add_argument("--parcel", required=True)
    add.add_argument("--hours", type=int, required=True)
    add.add_argument("--who", required=True)
    add.add_argument("--at", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%s\n" % extend.add(conn, args.parcel, args.hours, args.who, args.at))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
