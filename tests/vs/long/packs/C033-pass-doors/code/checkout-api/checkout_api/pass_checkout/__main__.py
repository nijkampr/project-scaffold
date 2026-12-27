"""python3 -m checkout_api.pass_checkout --store FILE take --messages FILE | payout --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.pass_checkout import payout, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_checkout.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_checkout")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="messages, one JSON object a line")
    one.add_argument("--messages", required=True)
    one = sub.add_parser("payout", help="pay the open givebacks of before a day")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.messages, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    take.take(conn, json.loads(line), settings())
    elif args.command == "payout":
        out.write("%d givebacks, %d cents\n" % payout.run(conn, args.day))
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
