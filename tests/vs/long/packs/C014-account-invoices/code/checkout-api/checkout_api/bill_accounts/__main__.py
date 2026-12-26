"""python3 -m checkout_api.bill_accounts --store FILE open --account BA-1 --name N --kind office --day 2026-01-31"""
import argparse
import sys

from checkout_api.bill_accounts import opening, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bill_accounts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("open", help="a new account")
    for name in ("account", "name", "kind", "day"):
        new.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("invoice day %d\n" % opening.run(conn, args.account, args.name, args.kind, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
