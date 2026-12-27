"""python3 -m settlement_worker.pass_renewals --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.pass_renewals import bank, run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_renewals.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_renewals")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the charges of the passes that run out")
    one.add_argument("--day", required=True)
    one = sub.add_parser("answer", help="what the bank says about a charge")
    one.add_argument("--charge", required=True)
    one.add_argument("--result", required=True)
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        config = settings()
        for ident in run.run(conn, args.day, config, config["lead_days"]):
            out.write("%s\n" % ident)
    elif args.command == "answer":
        bank.answer(conn, args.charge, args.result, args.day)
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
