"""python3 -m ledger_service.staff_payroll --store FILE run --room ROOM_FILE --day 2026-01-31"""
import argparse
import sys

from ledger_service.staff_payroll import book, store
from settlement_worker.staff_room import store as room_store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_payroll")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="book what is new and make the reports that are due")
    one.add_argument("--room", required=True, help="the store of the discount room")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn, room = store.connect(args.store), room_store.connect(args.room)
    out.write("%d rows\n" % book.run(conn, room, args.day))
    conn.close()
    room.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
