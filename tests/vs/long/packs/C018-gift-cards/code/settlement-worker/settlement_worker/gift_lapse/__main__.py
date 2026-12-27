"""python3 -m settlement_worker.gift_lapse --store FILE run --day 2026-01-31 --cards FILE"""
import argparse
import sqlite3
import sys

from . import run, store


def read_only(path):
    """The store of another module, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_lapse")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    night = sub.add_parser("run", help="what ran out")
    night.add_argument("--day", required=True)
    night.add_argument("--cards", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d lapses\n" % len(run.run(conn, read_only(args.cards), args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
