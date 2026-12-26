"""python3 -m checkout_api.plan_uses --store FILE take --desk FILE --drop DL-1 --order TP1 --member MB-1 --day DAY --at TIME"""
import argparse
import contextlib
import json
import os
import sqlite3
import sys

from checkout_api.plan_uses import collect, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "plan_uses.json")


def config():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_uses")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="a delivery")
    for name in ("desk", "drop", "order", "member", "day", "at"):
        one.add_argument("--" + name, required=True)
    sub.add_parser("collect", help="the fees to the bank").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        settings = config()
        with contextlib.closing(sqlite3.connect(args.desk)) as desk:
            desk.row_factory = sqlite3.Row
            kind = take.take(conn, desk, {name: getattr(args, name) for name in ("drop", "order", "member", "day", "at")},
                             settings["allowance"], settings["fee_cents"])
        out.write("%s %s\n" % (args.drop, kind or "no plan"))
    else:
        out.write("%d fees, %d cents\n" % collect.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
