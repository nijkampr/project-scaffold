"""python3 -m checkout_api.age_lines --store FILE list --day 2026-01-31"""
import argparse
import sys

from checkout_api.age_lines import lines, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_lines")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("list", help="the drops of a day that need an ID")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d drops\n" % len(lines.of_day(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
