"""python3 -m checkout_api.shift_rosters --store FILE remind --day 2026-01-31"""
import argparse
import sys

from checkout_api.shift_rosters import remind, store, week


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_rosters")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("remind", help="the reminders for a day").add_argument("--day", required=True)
    sub.add_parser("week", help="what is planned in seven days").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "remind":
        out.write("%d reminders\n" % remind.run(conn, args.day))
    else:
        week.print_week(conn, args.day, out)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
