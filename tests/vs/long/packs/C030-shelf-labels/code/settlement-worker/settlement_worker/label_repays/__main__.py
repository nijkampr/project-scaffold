"""python3 -m settlement_worker.label_repays --store FILE send --day 2026-01-31"""
import argparse
import sys

from settlement_worker.label_repays import send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="label_repays")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("send", help="the transfer of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d repayments, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
