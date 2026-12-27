"""python3 -m ledger_service.bag_stock --store FILE run --day 2026-01-31"""
import argparse
import json
import sys

from ledger_service.bag_stock import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_stock")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the messages in a file").add_argument("--file", required=True)
    sub.add_parser("run", help="count the days before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            messages = json.load(handle)
        out.write("%d taken\n" % sum(count.take(conn, message) for message in messages))
    else:
        out.write("%d rows\n" % count.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
