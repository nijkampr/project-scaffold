"""python3 -m ledger_service.cold_scores --store PATH count --holds PATH --day YYYY-MM-DD"""
import argparse
import sqlite3
import sys

from ledger_service.cold_scores import store

LIMIT = 80


def count(conn, holds, day):
    """The share of the readings of a day that were above 8 degrees, per hall."""
    rows = holds.execute("SELECT p.hall, COUNT(*), SUM(r.temp > ?) FROM readings r JOIN packings p USING (order_no) "
                         "WHERE p.day = ? GROUP BY p.hall ORDER BY p.hall", (LIMIT, day)).fetchall()
    with conn:
        conn.executemany("INSERT OR REPLACE INTO scores VALUES (?, ?, ?, ?)", [(day,) + tuple(r) for r in rows])
    return len(rows)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_scores")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("count")
    one.add_argument("--holds", required=True)
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    holds = sqlite3.connect(args.holds)
    try:
        out.write("%d halls\n" % count(conn, holds, args.day))
    finally:
        holds.close()
        conn.close()


if __name__ == "__main__":
    main()
