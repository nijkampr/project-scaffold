"""python3 -m ledger_service.loyal_letters --store FILE run --day 2026-01-31"""
import argparse
import json
import sys

from ledger_service.loyal_letters import send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_letters")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("feed", help="moves of points, one JSON object per line").add_argument("--file", required=True)
    sub.add_parser("run", help="the letters that are due on a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "feed":
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    send.take(conn, json.loads(line))
    else:
        out.write("%d letters\n" % len(send.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
