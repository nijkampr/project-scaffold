"""python3 -m checkout_api.fee_hints --store FILE send --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.fee_hints import send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "fee_hints.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="fee_hints")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("send", help="the reminder mails of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        free_from = json.load(handle)["free_from_cents"]
    conn = store.connect(args.store)
    out.write("%d sent\n" % len(send.run(conn, args.day, free_from)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
