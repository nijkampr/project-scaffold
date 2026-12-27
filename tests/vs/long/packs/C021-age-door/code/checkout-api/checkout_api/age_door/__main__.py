"""python3 -m checkout_api.age_door --store FILE take --msg JSON | close --day 2026-01-31"""
import argparse
import json
import sys

from checkout_api.age_door import intake, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_door")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="one message of a handheld")
    one.add_argument("--msg", required=True)
    one = sub.add_parser("close", help="the drops of a day without a check")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        out.write("%s\n" % ("taken" if intake.take(conn, json.loads(args.msg)) else "not taken"))
    else:
        out.write("%d closed\n" % len(intake.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
