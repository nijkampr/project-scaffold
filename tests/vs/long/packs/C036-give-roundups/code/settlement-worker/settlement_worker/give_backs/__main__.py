"""python3 -m settlement_worker.give_backs --store FILE run --day 2026-01-31 --gifts CHECKOUT"""
import argparse
import sqlite3
import sys

from settlement_worker.give_backs import back, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="give_backs")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="what goes back for the refunds of before a day")
    run.add_argument("--day", required=True)
    run.add_argument("--gifts", required=True, help="the store of the checkout")
    sub.add_parser("send", help="the transfers of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        gifts = sqlite3.connect(args.gifts)
        gifts.row_factory = sqlite3.Row
        for ident in back.run(conn, gifts, args.day):
            out.write("%s\n" % ident)
        gifts.close()
    else:
        out.write("%d give-backs, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
