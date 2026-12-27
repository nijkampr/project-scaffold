"""python3 -m settlement_worker.stamp_cash --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.stamp_cash import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "stamp_cash.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="stamp_cash")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the requests of before a day").add_argument("--day", required=True)
    sub.add_parser("send", help="the money run of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            settings = json.load(handle)
        for ident in run.run(conn, args.day, settings["card_cents"], settings["card_stamps"]):
            out.write("%s\n" % ident)
    else:
        out.write("%d payments, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
