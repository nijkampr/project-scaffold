"""python3 -m settlement_worker.crate_refunds --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.crate_refunds import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "crate_refunds.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="crate_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "the refunds of the returns of before a day"), ("send", "the transfer of a day")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            rates = json.load(handle)["cents_per_crate"]
        for row in run.run(conn, args.day, rates):
            out.write("%s %s %d cents\n" % (row["id"], row["return_id"], row["cents"]))
    else:
        out.write("%d refunds, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
