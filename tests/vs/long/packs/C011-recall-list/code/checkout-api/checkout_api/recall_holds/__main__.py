"""python3 -m checkout_api.recall_holds --store FILE run --day 2026-01-31 --intake FILE"""
import argparse
import sys

from checkout_api.recall_holds import hold, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_holds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run_args = sub.add_parser("run", help="hold what was called back")
    run_args.add_argument("--day", required=True)
    run_args.add_argument("--intake", required=True, help="the store of the intake")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for hall, article, lot in hold.run(conn, args.day, args.intake):
        out.write("%s %s %s\n" % (hall, article, lot))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
