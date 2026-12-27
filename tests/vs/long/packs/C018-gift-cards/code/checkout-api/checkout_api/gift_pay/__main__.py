"""python3 -m checkout_api.gift_pay --store FILE post --day 2026-01-31 --givebacks FILE"""
import argparse
import sqlite3
import sys

from . import post, store


def read_only(path):
    """The store of another module, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    night = sub.add_parser("post", help="what the other modules made goes on the cards")
    night.add_argument("--day", required=True)
    night.add_argument("--givebacks", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d moves\n" % post.run(conn, args.day, read_only(args.givebacks)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
