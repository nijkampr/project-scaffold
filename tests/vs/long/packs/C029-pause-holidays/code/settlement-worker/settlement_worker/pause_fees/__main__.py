"""python3 -m settlement_worker.pause_fees --store PATH run --day DAY --pauses PAUSES --standing STANDING"""
import argparse
import sys
import json
import os
import sqlite3

from settlement_worker.pause_fees import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pause_fees")
    parser.add_argument("--store", required=True)
    one = parser.add_subparsers(dest="command", required=True).add_parser("run")
    one.add_argument("--day", required=True)
    one.add_argument("--pauses", required=True)
    one.add_argument("--standing", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    others = [sqlite3.connect(path) for path in (args.pauses, args.standing)]
    for other in others:
        other.row_factory = sqlite3.Row
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                        "pause_fees.json")
    with open(path, encoding="utf-8") as handle:
        cents = json.load(handle)["week_cents"]
    run.run(conn, others[0], others[1], args.day, cents)
    for other in others:
        other.close()
    out.write("done\n")
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
