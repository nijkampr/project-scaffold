"""One page for the morning: what comes back, who works, what is driven and what is expected."""
from toolhire.rules import dates, layout, shifts
from toolhire.store import complaints, deliveries, purchases, rentals, staff, vehicles


def _section(title, lines):
    return ["", title] + (["  " + line for line in lines] or ["  nothing"])


def page(conn, cfg, day):
    lines = [layout.heading("%s: %s" % (cfg.shop_name, day.isoformat()))]
    closed = conn.execute("SELECT note FROM closed_days WHERE date = ?", (day.isoformat(),)).fetchone()
    if closed is not None:
        lines.append("The shop is closed: %s" % closed["note"])
    due = []
    for row in rentals.open_rentals(conn):
        rental = rentals.get(conn, row["id"])
        if rental["due_date"] <= day.isoformat():
            late = "" if rental["due_date"] == day.isoformat() else " (was due %s)" % rental["due_date"]
            due.append("%s %s%s" % (rental["code"], rental["customer_name"], late))
    lines += _section("To come back", due)
    lines += _section("At work", ["%s %s-%s" % (row["name"], shifts.show_clock(row["start"]),
                                                shifts.show_clock(row["end"])) for row in staff.day_of(conn, day)])
    lines += _section("Delivery runs", ["%s, %d stops" % (run["driver_name"], len(deliveries.stops(conn, run["id"])))
                                        for run in deliveries.on_day(conn, day)])
    expected = [order for order in purchases.listing(conn, "sent") if order["expected"] <= day.isoformat()]
    lines += _section("Parts expected", ["order %d from %s" % (order["id"], order["supplier_name"])
                                         for order in expected])
    lines += _section("Vehicles due", ["%s before %s" % (row["plate"], row["inspection_due"])
                                       for row in vehicles.due(conn, day, 14)])
    lines += _section("Complaints waiting", ["%d %s" % (row["id"], row["customer_name"])
                                             for row in complaints.waiting(conn, day)])
    return lines


def agenda(args, conn, cfg):
    lines = page(conn, cfg, dates.parse(args.date))
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def register(sub):
    parser = sub.add_parser("agenda", help="what happens on a day")
    parser.add_argument("--date", required=True)
    parser.add_argument("--file")
    parser.set_defaults(run=agenda)
