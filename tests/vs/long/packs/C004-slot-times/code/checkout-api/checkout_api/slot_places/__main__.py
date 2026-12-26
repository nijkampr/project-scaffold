"""python3 -m checkout_api.slot_places --store FILE run --day 2026-01-31"""
import argparse
import sys

from checkout_api.slot_places import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="slot_places")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="count what came in").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d messages\n" % run.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
