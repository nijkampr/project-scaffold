"""python3 -m checkout_api.tip_handovers --store FILE take --message '{"msg": "HM-1", ...}'"""
import argparse
import json
import sys

from checkout_api.tip_handovers import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="tip_handovers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="one message of a device").add_argument("--message", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    taken = take.take(conn, json.loads(args.message))
    out.write("%s\n" % ("taken" if taken else "nothing changed"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
