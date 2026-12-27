"""python3 -m settlement_worker.deposit_letters --store FILE write --day 2026-01-31"""
import argparse
import sys

from settlement_worker.deposit_letters import store, write


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_letters")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("write", help="the weeks before the week of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d letters\n" % len(write.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
