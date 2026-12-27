"""python3 -m ledger_service.refer_totals --store FILE --orders FILE count --day 2026-01-31"""
import argparse
import sys

from ledger_service.refer_totals import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="refer_totals")
    parser.add_argument("--store", required=True)
    parser.add_argument("--orders", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("count", help="count what came in since the count before").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    orders = store.sqlite3.connect(args.orders)
    orders.row_factory = store.sqlite3.Row
    out.write("%d deliveries\n" % sum(count.run(conn, orders, args.day).values()))
    orders.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
