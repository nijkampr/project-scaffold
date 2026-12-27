"""python3 -m checkout_api.pause_requests --store PATH run --day DAY"""
import argparse
import sys

from checkout_api.pause_requests import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pause_requests")
    parser.add_argument("--store", required=True)
    one = parser.add_subparsers(dest="command", required=True).add_parser("run")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d taken\n" % run.run(conn, args.day))
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
