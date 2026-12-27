"""python3 -m settlement_worker.gift_settle --store FILE run --day 2026-01-31"""
import argparse
import sys

from . import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_settle")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="what was delivered is settled").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d givebacks\n" % len(run.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
