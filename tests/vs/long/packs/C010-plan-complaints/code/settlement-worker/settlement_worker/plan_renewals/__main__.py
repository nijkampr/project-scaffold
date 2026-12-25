"""python3 -m settlement_worker.plan_renewals --store FILE run --desk FILE --day 2026-01-21"""
import argparse
import contextlib
import json
import os
import sqlite3
import sys

from settlement_worker.plan_renewals import bank, run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "plan_renewals.json")


def config():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_renewals")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    night = sub.add_parser("run", help="charge the plans that are due")
    night.add_argument("--desk", required=True)
    night.add_argument("--day", required=True)
    said = sub.add_parser("answer", help="what the bank says")
    said.add_argument("--charge", required=True)
    said.add_argument("--result", required=True, choices=("paid", "failed"))
    said.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        settings = config()
        with contextlib.closing(sqlite3.connect(args.desk)) as desk:
            for ident in run.run(conn, desk, args.day, {"month": settings["month_cents"], "year": settings["year_cents"]}):
                out.write("%s\n" % ident)
    else:
        out.write("%s %s\n" % (args.charge, args.result if bank.answer(conn, args.charge, args.result, args.day) else "as it was"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
