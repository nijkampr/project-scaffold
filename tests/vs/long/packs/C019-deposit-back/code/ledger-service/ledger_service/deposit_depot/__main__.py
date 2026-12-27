"""python3 -m ledger_service.deposit_depot --store FILE take --file MESSAGES"""
import argparse
import json
import sys

from ledger_service.deposit_depot import intake, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_depot")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="messages, one in JSON on each line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        out.write("%d counts\n" % sum(intake.take(conn, json.loads(line)) for line in handle))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
