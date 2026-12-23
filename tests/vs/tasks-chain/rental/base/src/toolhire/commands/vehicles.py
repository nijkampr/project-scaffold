"""Vans and trailers."""
import re

from toolhire.errors import HireError
from toolhire.rules import dates, layout, money
from toolhire.store import vehicles


def _litres(text):
    found = re.fullmatch(r"(\d+)(?:\.(\d))?", text)
    if not found:
        raise HireError("not a number of litres (one decimal at most): %r" % text)
    return int(found.group(1)) * 10 + int(found.group(2) or 0)


def vehicle_add(args, conn, cfg):
    due = dates.parse(args.inspection) if args.inspection else None
    vehicles.add(conn, args.plate, args.name, due)
    print(args.plate.upper())


def vehicle_list(args, conn, cfg):
    rows = [(row["plate"], row["name"], vehicles.odometer(conn, row["id"]), row["inspection_due"] or "-")
            for row in vehicles.listing(conn)]
    print(layout.table(("plate", "name", "km", "inspection"), rows, right=(2,)))


def vehicle_trip(args, conn, cfg):
    driven = vehicles.trip(conn, args.plate, dates.parse(args.date), args.reading, args.purpose)
    print("driven: %d km" % driven)


def vehicle_fuel(args, conn, cfg):
    vehicles.fuel(conn, args.plate, dates.parse(args.date), _litres(args.litres), money.parse(args.amount))
    print("noted %s" % args.plate.upper())


def vehicle_sell(args, conn, cfg):
    vehicles.sell(conn, args.plate)
    print("sold %s" % args.plate.upper())


def vehicle_year(args, conn, cfg):
    for row in vehicles.listing(conn):
        print("%s: %s" % (row["plate"], vehicles.summary(conn, row["id"], args.year)))


def vehicle_due(args, conn, cfg):
    found = vehicles.due(conn, dates.parse(args.date), args.within)
    for row in found:
        print("%s  %s  inspection before %s" % (row["plate"], row["name"], row["inspection_due"]))
    if not found:
        print("no inspection is due")


def register(sub):
    parser = sub.add_parser("vehicle", help="vans and trailers").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("plate")
    add.add_argument("name")
    add.add_argument("--inspection")
    add.set_defaults(run=vehicle_add)
    parser.add_parser("list").set_defaults(run=vehicle_list)
    trip = parser.add_parser("trip")
    trip.add_argument("plate")
    trip.add_argument("reading", type=int)
    trip.add_argument("--date", required=True)
    trip.add_argument("--purpose", required=True)
    trip.set_defaults(run=vehicle_trip)
    fuel = parser.add_parser("fuel")
    fuel.add_argument("plate")
    fuel.add_argument("litres")
    fuel.add_argument("amount")
    fuel.add_argument("--date", required=True)
    fuel.set_defaults(run=vehicle_fuel)
    sell = parser.add_parser("sell")
    sell.add_argument("plate")
    sell.set_defaults(run=vehicle_sell)
    year = parser.add_parser("year")
    year.add_argument("year", type=int)
    year.set_defaults(run=vehicle_year)
    due = parser.add_parser("due")
    due.add_argument("--date", required=True)
    due.add_argument("--within", type=int, default=30)
    due.set_defaults(run=vehicle_due)
