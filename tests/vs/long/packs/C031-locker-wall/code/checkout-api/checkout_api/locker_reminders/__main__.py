"""python3 -m checkout_api.locker_reminders --store FILE run --day 2026-01-31"""
import argparse
import sys

from checkout_api.locker_reminders import remind, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="locker_reminders")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the reminders of a morning").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d reminders\n" % len(remind.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
