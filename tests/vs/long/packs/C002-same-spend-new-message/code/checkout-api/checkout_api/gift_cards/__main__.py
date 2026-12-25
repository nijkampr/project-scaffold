"""python3 -m checkout_api.gift_cards --store FILE show GC-1234567"""
import argparse
import sys

from checkout_api.gift_cards import cards, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_cards")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show", help="the balance and the moves of a card").add_argument("card")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%s %d cents\n" % (args.card, cards.balance(conn, args.card)))
    for row in conn.execute("SELECT * FROM moves WHERE card = ? ORDER BY at, id", (args.card,)):
        out.write("%s %s %s %d %s\n" % (row["at"], row["id"], row["kind"], row["cents"], row["remark"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
