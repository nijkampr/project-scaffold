"""python3 -m settlement_worker.refer_returns --store FILE --grants FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.refer_returns import back, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="refer_returns")
    parser.add_argument("--store", required=True)
    parser.add_argument("--grants", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="take back the credit of what was given back before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    grants = store.sqlite3.connect(args.grants)
    grants.row_factory = store.sqlite3.Row
    out.write("%d grants\n" % len(back.run(conn, grants, args.day)))
    grants.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
