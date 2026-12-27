import argparse
import json
import os
import sys

from settlement_worker.piece_fill import intake, run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "piece_fill.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="piece_fill")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="take a file of messages").add_argument("--file", required=True)
    sub.add_parser("run", help="price the shifts before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    intake.take(conn, json.loads(line))
        conn.commit()
    else:
        with open(CONFIG, encoding="utf-8") as handle:
            cents = json.load(handle)["cents_per_case"]
        out.write("%d shifts\n" % run.run(conn, args.day, cents))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
