"""python3 -m checkout_api.tip_gifts --store FILE take --message '{"msg": "TM-1", ...}'"""
import argparse
import json
import os
import sys

from checkout_api.tip_gifts import store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "tip_gifts.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="tip_gifts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="one message of the app").add_argument("--message", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn = store.connect(args.store)
    taken = take.take(conn, json.loads(args.message), config["most_cents"])
    out.write("%s\n" % ("taken" if taken else "nothing changed"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
