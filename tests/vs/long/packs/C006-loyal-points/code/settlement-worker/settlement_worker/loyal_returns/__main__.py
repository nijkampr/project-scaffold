"""python3 -m settlement_worker.loyal_returns --store FILE run --day 2026-01-31"""
import argparse
import json
import sys

from settlement_worker.loyal_returns import run, store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_returns")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("feed", help="messages, one JSON object per line").add_argument("--file", required=True)
    sub.add_parser("run", help="the points of the returns of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "feed":
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    take.take(conn, json.loads(line))
    else:
        out.write("%d takes\n" % len(run.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
