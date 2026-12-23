"""Complaints."""
from toolhire.rules import dates, layout
from toolhire.store import complaints


def complaint_add(args, conn, cfg):
    print(complaints.open_complaint(conn, args.rental, args.subject, args.text, dates.parse(args.date)))


def complaint_note(args, conn, cfg):
    complaints.note(conn, args.complaint, args.by, args.text, dates.parse(args.date))
    print("noted on %d" % args.complaint)


def complaint_close(args, conn, cfg):
    complaints.close(conn, args.complaint, dates.parse(args.date))
    print("closed %d" % args.complaint)


def complaint_show(args, conn, cfg):
    row = complaints.get(conn, args.complaint)
    print("complaint %d, rental %d, %s (%s)" % (row["id"], row["rental_id"], row["customer_name"], row["subject"]))
    print("\n".join(layout.wrap("%s: %s" % (row["date"], row["text"]))))
    for note in complaints.notes(conn, args.complaint):
        print("\n".join(layout.wrap("%s %s: %s" % (note["date"], note["name"], note["text"]))))
    print("closed %s" % row["closed"] if row["closed"] else "open")


def complaint_list(args, conn, cfg):
    rows = [(row["id"], row["date"], row["customer_name"], row["subject"], row["closed"] or "open")
            for row in complaints.listing(conn, args.all)]
    print(layout.table(("no", "date", "customer", "about", "closed"), rows, right=(0,)) if rows else "no complaints")


def complaint_waiting(args, conn, cfg):
    for row in complaints.waiting(conn, dates.parse(args.date)):
        print("%d  %s  %s  waiting since %s" % (row["id"], row["customer_name"], row["subject"], row["date"]))


def register(sub):
    parser = sub.add_parser("complaint", help="complaints").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("rental", type=int)
    add.add_argument("text")
    add.add_argument("--subject", choices=complaints.SUBJECTS, default="other")
    add.add_argument("--date", required=True)
    add.set_defaults(run=complaint_add)
    note = parser.add_parser("note")
    note.add_argument("complaint", type=int)
    note.add_argument("text")
    note.add_argument("--by", type=int, required=True)
    note.add_argument("--date", required=True)
    note.set_defaults(run=complaint_note)
    close = parser.add_parser("close")
    close.add_argument("complaint", type=int)
    close.add_argument("--date", required=True)
    close.set_defaults(run=complaint_close)
    show = parser.add_parser("show")
    show.add_argument("complaint", type=int)
    show.set_defaults(run=complaint_show)
    listing = parser.add_parser("list")
    listing.add_argument("--all", action="store_true")
    listing.set_defaults(run=complaint_list)
    waiting = parser.add_parser("waiting")
    waiting.add_argument("--date", required=True)
    waiting.set_defaults(run=complaint_waiting)
