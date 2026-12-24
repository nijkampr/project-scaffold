"""Small jobs a person on duty runs on a ledger host."""
import argparse
import sys

from ledger_service import balances, db, integrity

#+ 2025-07-25 cli: balance of an account and the integrity run
def build_parser():
    parser = argparse.ArgumentParser(prog="ledger")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("balance").add_argument("account")
    sub.add_parser("check")
    return parser


def main(argv=None, conn=None, out=sys.stdout):
    args = build_parser().parse_args(argv)
    conn = conn or db.connect("ledger.db")
    if args.command == "balance":
        out.write("%d\n" % balances.of(conn, args.account))
        return 0
    found = integrity.run(conn)
    out.write("".join("%s %d\n" % (name, len(rows)) for name, rows in sorted(found.items())))
    return 1 if any(found.values()) else 0
#-
