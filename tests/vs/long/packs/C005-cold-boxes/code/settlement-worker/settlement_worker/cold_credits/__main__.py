"""python3 -m settlement_worker.cold_credits --store PATH run --holds PATH --day YYYY-MM-DD
python3 -m settlement_worker.cold_credits --store PATH send --day YYYY-MM-DD
"""
import argparse
import sqlite3
import sys

from settlement_worker.cold_credits import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_credits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run")
    one.add_argument("--holds", required=True)
    one.add_argument("--day", required=True)
    one = sub.add_parser("send")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    try:
        if args.command == "run":
            holds = sqlite3.connect(args.holds)
            try:
                out.write("%d credits\n" % len(run.run(conn, holds, args.day)))
            finally:
                holds.close()
        else:
            out.write("%d sent\n" % send.send(conn, args.day))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
