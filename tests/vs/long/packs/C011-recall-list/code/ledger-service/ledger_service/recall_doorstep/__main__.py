"""python3 -m ledger_service.recall_doorstep --store FILE run --day 2026-01-31"""
import argparse
import sys

from ledger_service.recall_doorstep import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_doorstep")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="book what came back before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d entries\n" % book.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
