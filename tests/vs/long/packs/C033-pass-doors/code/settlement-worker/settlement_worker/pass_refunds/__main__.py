"""python3 -m settlement_worker.pass_refunds --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.pass_refunds import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_refunds.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("cancel", help="a member cancels a pass")
    one.add_argument("--pass", required=True)
    one.add_argument("--day", required=True)
    one = sub.add_parser("run", help="the refunds of the cancels of before a day")
    one.add_argument("--day", required=True)
    one = sub.add_parser("send", help="the transfer of a day")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "cancel":
        run.cancel(conn, getattr(args, "pass"), args.day)
    elif args.command == "run":
        for charge, cents in run.run(conn, args.day):
            out.write("%s %d cents\n" % (charge, cents))
    elif args.command == "send":
        out.write("%d refunds, %d cents\n" % send.send(conn, args.day))
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
