"""python3 -m checkout_api.label_till --store FILE ring --sale '{"sale": "SA-1", ...}'"""
import argparse
import json
import sys

from checkout_api.label_till import ring, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="label_till")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ring", help="a sale from a lane").add_argument("--sale", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for ident in ring.sale(conn, json.loads(args.sale)):
        row = conn.execute("SELECT * FROM lines WHERE id = ?", (ident,)).fetchone()
        out.write("%s %s %d cents\n" % (ident, row["sku"], row["cents"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
