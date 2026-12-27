"""python3 -m checkout_api.deposit_door --store FILE take --file MESSAGES"""
import argparse
import json
import sys

from checkout_api.deposit_door import intake, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_door")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="messages, one in JSON on each line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        for line in handle:
            out.write("%s\n" % intake.take(conn, json.loads(line)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
