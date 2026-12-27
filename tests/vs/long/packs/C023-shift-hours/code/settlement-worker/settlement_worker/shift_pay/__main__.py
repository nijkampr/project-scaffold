"""python3 -m settlement_worker.shift_pay --store FILE run --day 2026-01-31 --stints CLOCKS"""
import argparse
import json
import os
import sys

from settlement_worker.shift_pay import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "shift_pay.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the lines of the stints of before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--stints", required=True, help="the store of checkout_api.shift_clocks")
    sub.add_parser("send", help="the transfer of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            config = json.load(handle)
        stints = store.stints(args.stints)
        out.write("%d lines\n" % len(run.run(conn, stints, args.day, config)))
        stints.close()
    else:
        for carrier, cents in sorted(send.send(conn, args.day).items()):
            out.write("%s %d cents\n" % (carrier, cents))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
