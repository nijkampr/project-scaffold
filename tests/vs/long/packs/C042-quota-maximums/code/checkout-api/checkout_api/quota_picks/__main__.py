"""python3 -m checkout_api.quota_picks --store FILE run --day 2026-01-31 --limits FILE"""
import argparse
import sys

from checkout_api.quota_limits import store as rule_store
from checkout_api.quota_picks import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="quota_picks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the picking of a day")
    one.add_argument("--day", required=True)
    one.add_argument("--limits", required=True, help="the store of the maximums")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    rules = rule_store.connect(args.limits)
    out.write("%d taken off\n" % len(run.run(conn, rules, args.day, args.day + "T04:00:00Z")))
    rules.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
