"""python3 -m settlement_worker.staff_pantry --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.staff_pantry import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_pantry")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the returns of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d give-backs\n" % run.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
