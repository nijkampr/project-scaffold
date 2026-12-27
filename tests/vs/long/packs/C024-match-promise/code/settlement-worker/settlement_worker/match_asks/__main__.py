"""python3 -m settlement_worker.match_asks --store FILE take --file asks.json"""
import argparse
import json
import os
import sys

from settlement_worker.match_asks import ask, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "match_asks.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_asks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="asks from the door, from a file").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    with open(args.file, encoding="utf-8") as handle:
        messages = json.load(handle)
    for message in messages:
        out.write("%s\n" % (ask.take(conn, message, config["ask_rivals"]) or "nothing"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
