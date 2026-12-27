"""python3 -m ledger_service.fee_statements --store FILE write --day 2026-01-31"""
import argparse
import sys

from ledger_service.fee_statements import store, write


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="fee_statements")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("write", help="lines for what came in before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d lines\n" % len(write.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
