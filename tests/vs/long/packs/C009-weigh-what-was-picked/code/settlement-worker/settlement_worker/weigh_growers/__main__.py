"""python3 -m settlement_worker.weigh_growers --store FILE pay --day 2026-01-31"""
import argparse
import sys

from settlement_worker.weigh_growers import pay, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_growers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pay", help="pay what came in before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for ident in pay.run(conn, args.day):
        out.write("%s\n" % ident)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
