"""python3 -m checkout_api.recall_intake --store FILE run --day 2026-01-31"""
import argparse
import sys

from checkout_api.recall_intake import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_intake")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="take what came in before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d new lots\n" % take.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
