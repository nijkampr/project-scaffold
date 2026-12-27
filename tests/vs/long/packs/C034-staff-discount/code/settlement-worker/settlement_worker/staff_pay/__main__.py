"""python3 -m settlement_worker.staff_pay --store FILE send --room ROOM_FILE --day 2026-01-29"""
import argparse
import sys

from settlement_worker.staff_pay import send, store
from settlement_worker.staff_room import store as room_store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("send", help="the transfer of a day")
    one.add_argument("--room", required=True, help="the store of the discount room")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn, room = store.connect(args.store), room_store.connect(args.room)
    out.write("%d credits, %d cents\n" % send.send(conn, room, args.day))
    conn.close()
    room.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
