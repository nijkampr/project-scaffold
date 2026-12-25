"""python3 -m checkout_api.plan_desk --store FILE take --msg PA-1 --member MB-1 --kind pause --tapped TIME --at TIME"""
import argparse
import sys

from checkout_api.plan_desk import changes, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_desk")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("take", help="a change from the app")
    for name in ("msg", "member", "kind", "tapped", "at"):
        take.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    state = changes.take(conn, {name: getattr(args, name) for name in ("msg", "member", "kind", "tapped", "at")})
    out.write("%s %s\n" % (args.member, state or "seen before"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
