"""python3 -m settlement_worker.swap_carriers --store FILE run --day 2026-01-31 --orders FILE"""
import argparse
import sys

from settlement_worker.swap_carriers import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_carriers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the notices for the changes of the day before")
    one.add_argument("--day", required=True)
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d notices\n" % len(run.run(conn, args.orders, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
