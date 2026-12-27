"""python3 -m settlement_worker.damage_replies --store FILE list --carrier brandts"""
import argparse
import sys

from settlement_worker.damage_replies import store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="damage_replies")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="the credit notes of a carrier").add_argument("--carrier", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for row in conn.execute("SELECT * FROM credits WHERE carrier = ? ORDER BY day, id", (args.carrier,)):
        out.write("%s %s %d %s %s\n" % (row["id"], row["claim"], row["cents"], row["via"], row["reason"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
