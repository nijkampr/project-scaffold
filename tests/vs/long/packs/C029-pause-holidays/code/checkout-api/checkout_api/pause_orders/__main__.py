"""python3 -m checkout_api.pause_orders --store PATH run --day DAY --pauses PAUSES"""
import argparse
import sys
import sqlite3

from checkout_api.pause_orders import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pause_orders")
    parser.add_argument("--store", required=True)
    one = parser.add_subparsers(dest="command", required=True).add_parser("run")
    one.add_argument("--day", required=True)
    one.add_argument("--pauses", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    pauses = sqlite3.connect(args.pauses)
    pauses.row_factory = sqlite3.Row
    run.run(conn, pauses, args.day)
    pauses.close()
    out.write("done\n")
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
