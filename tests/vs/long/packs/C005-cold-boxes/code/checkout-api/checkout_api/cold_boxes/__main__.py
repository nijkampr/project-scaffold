"""python3 -m checkout_api.cold_boxes --store PATH close --day YYYY-MM-DD"""
import argparse
import sys

from checkout_api.cold_boxes import store


def close(conn, day):
    """Notes the boxes that left on the day and are not back. Returns their numbers."""
    rows = conn.execute("SELECT o.box, o.order_no FROM scans o WHERE o.kind = 'out' AND substr(o.at, 1, 10) = ? AND NOT EXISTS "
                        "(SELECT 1 FROM scans b WHERE b.kind = 'back' AND b.box = o.box AND b.at > o.at) ORDER BY o.box",
                        (day,)).fetchall()
    with conn:
        conn.executemany("INSERT OR IGNORE INTO missing VALUES (?, ?, ?)", [(r["box"], day, r["order_no"]) for r in rows])
    return [r["box"] for r in rows]


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_boxes")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("close")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    try:
        out.write("%d boxes not back\n" % len(close(conn, args.day)))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
