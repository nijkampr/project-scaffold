"""Staff and the roster."""
from toolhire.rules import dates, layout, shifts
from toolhire.store import staff


def staff_add(args, conn, cfg):
    print(staff.add(conn, args.name, args.role))


def staff_list(args, conn, cfg):
    rows = [(row["id"], row["name"], row["role"]) for row in staff.listing(conn, args.role)]
    print(layout.table(("no", "name", "role"), rows, right=(0,)))


def staff_leave(args, conn, cfg):
    gone = staff.leave(conn, args.staff, dates.parse(args.date))
    print("shifts taken off: %d" % gone)


def shift_add(args, conn, cfg):
    print(staff.plan(conn, args.staff, dates.parse(args.date), shifts.clock(args.start), shifts.clock(args.end)))


def shift_cancel(args, conn, cfg):
    staff.cancel(conn, args.shift)
    print("cancelled %d" % args.shift)


def roster_day(conn, day):
    rows = [(row["id"], row["name"], row["role"], shifts.show_clock(row["start"]), shifts.show_clock(row["end"]))
            for row in staff.day_of(conn, day)]
    missing = [role for role in ("counter",) if not any(row[2] == role for row in rows)]
    lines = [day.isoformat()]
    if rows:
        lines.append(layout.table(("shift", "name", "role", "from", "to"), rows, right=(0,)))
    for role in missing:
        lines.append("nobody at the %s" % role)
    return lines


def roster_week(args, conn, cfg):
    monday, sunday = shifts.week_of(dates.parse(args.date))
    closed = {row["date"] for row in conn.execute("SELECT date FROM closed_days")}
    lines = []
    for day in dates.each(monday, sunday):
        if day.isoformat() in closed:
            lines.extend([day.isoformat(), "closed", ""])
        else:
            lines.extend(roster_day(conn, day) + [""])
    hours = [(row["name"], shifts.show_hours(staff.minutes_between(conn, row["id"], monday, sunday)))
             for row in staff.listing(conn)]
    lines.append(layout.table(("name", "hours"), hours, right=(1,)))
    if args.file:
        layout.write_page(args.file, lines)
        print("written %s" % args.file)
    else:
        print("\n".join(lines))


def register(sub):
    person = sub.add_parser("staff", help="the people of the shop").add_subparsers(dest="action", required=True)
    add = person.add_parser("add")
    add.add_argument("name")
    add.add_argument("--role", default="counter")
    add.set_defaults(run=staff_add)
    listing = person.add_parser("list")
    listing.add_argument("--role")
    listing.set_defaults(run=staff_list)
    leave = person.add_parser("leave")
    leave.add_argument("staff", type=int)
    leave.add_argument("--date", required=True)
    leave.set_defaults(run=staff_leave)

    shift = sub.add_parser("shift", help="shifts").add_subparsers(dest="action", required=True)
    add = shift.add_parser("add")
    add.add_argument("staff", type=int)
    add.add_argument("--date", required=True)
    add.add_argument("--from", dest="start", required=True)
    add.add_argument("--to", dest="end", required=True)
    add.set_defaults(run=shift_add)
    cancel = shift.add_parser("cancel")
    cancel.add_argument("shift", type=int)
    cancel.set_defaults(run=shift_cancel)

    roster = sub.add_parser("roster", help="who works when").add_subparsers(dest="action", required=True)
    week = roster.add_parser("week")
    week.add_argument("--date", required=True)
    week.add_argument("--file")
    week.set_defaults(run=roster_week)
