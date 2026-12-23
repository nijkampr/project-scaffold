"""Reports on the screen, the audit trail and the exports."""
from toolhire.rules import dates, money
from toolhire.store import audit, exchange, rentals


def revenue(args, conn, cfg):
    first, last = dates.parse(args.from_date), dates.parse(args.to)
    total = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM payments WHERE date BETWEEN ? AND ?",
                         (first.isoformat(), last.isoformat())).fetchone()[0]
    print("%s: received from %s to %s: %s" % (cfg.shop_name, first.isoformat(), last.isoformat(), money.show(total)))


def open_amounts(args, conn, cfg):
    total = 0
    for row in conn.execute("SELECT id FROM rentals WHERE return_date IS NOT NULL ORDER BY id"):
        left = rentals.owed(conn, row["id"])
        if left > 0:
            total += left
            print("rental %d  %s  %s" % (row["id"], rentals.get(conn, row["id"])["customer_name"], money.show(left)))
    print("total: %s" % money.show(total))


def stock(args, conn, cfg):
    rows = conn.execute("SELECT g.name, COUNT(t.id) AS tools, "
                        "SUM(CASE WHEN r.id IS NULL THEN 0 ELSE 1 END) AS out_now FROM tool_groups g "
                        "JOIN tools t ON t.group_id = g.id AND t.retired = 0 "
                        "LEFT JOIN rentals r ON r.tool_id = t.id AND r.return_date IS NULL GROUP BY g.id ORDER BY g.name")
    for row in rows:
        print("%s: %d tools, %d out" % (row["name"], row["tools"], row["out_now"]))


def audit_list(args, conn, cfg):
    for row in audit.entries(conn, args.entity):
        print("%d %s %s %d %s %s" % (row["id"], row["at"], row["entity"], row["entity_id"], row["action"], row["detail"]))


def export_json(args, conn, cfg):
    exchange.export_json(conn, args.file)
    print("written %s" % args.file)


def import_json(args, conn, cfg):
    exchange.import_json(conn, args.file)
    print("imported %s" % args.file)


def export_csv(args, conn, cfg):
    exchange.export_csv(conn, args.folder)
    print("written to %s" % args.folder)


def register(sub):
    report = sub.add_parser("report", help="reports").add_subparsers(dest="action", required=True)
    parser = report.add_parser("revenue")
    parser.add_argument("--from", dest="from_date", required=True)
    parser.add_argument("--to", required=True)
    parser.set_defaults(run=revenue)
    report.add_parser("open-amounts").set_defaults(run=open_amounts)
    report.add_parser("stock").set_defaults(run=stock)

    trail = sub.add_parser("audit", help="the audit trail").add_subparsers(dest="action", required=True)
    parser = trail.add_parser("list")
    parser.add_argument("--entity")
    parser.set_defaults(run=audit_list)

    export = sub.add_parser("export", help="write the data out").add_subparsers(dest="action", required=True)
    parser = export.add_parser("json")
    parser.add_argument("file")
    parser.set_defaults(run=export_json)
    parser = export.add_parser("csv")
    parser.add_argument("folder")
    parser.set_defaults(run=export_csv)
    incoming = sub.add_parser("import", help="read data in").add_subparsers(dest="action", required=True)
    parser = incoming.add_parser("json")
    parser.add_argument("file")
    parser.set_defaults(run=import_json)
