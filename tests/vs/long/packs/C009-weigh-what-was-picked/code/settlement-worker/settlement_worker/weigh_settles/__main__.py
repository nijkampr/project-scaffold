"""python3 -m settlement_worker.weigh_settles --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.weigh_settles import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "weigh_settles.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_settles")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "settle what was weighed before a day"), ("send", "the transfer of a day")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            over = json.load(handle)["over_permille"]
        for ident in run.run(conn, args.day, over):
            out.write("%s\n" % ident)
    else:
        out.write("%d orders, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
