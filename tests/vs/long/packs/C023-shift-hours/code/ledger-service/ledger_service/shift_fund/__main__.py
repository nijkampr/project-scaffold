"""python3 -m ledger_service.shift_fund --store FILE run --day 2026-01-31 --lines PAY"""
import argparse
import json
import os
import sys

from ledger_service.shift_fund import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "shift_fund.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_fund")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the contributions on the lines made up to a day")
    one.add_argument("--day", required=True)
    one.add_argument("--lines", required=True, help="the store of settlement_worker.shift_pay")
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn, lines = store.connect(args.store), store.lines(args.lines)
    out.write("%d contributions\n" % run.run(conn, lines, args.day, config))
    lines.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
