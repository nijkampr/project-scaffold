"""Commands for upkeep: init, rebuild and the audit trail."""
from .. import audit
from ..db import migrations
from ..maintenance import purge, rebuild, stats, verify
from ..orders import create


def init(conn, cfg, args):
    return "database ready, schema %d" % migrations.version(conn)


def rebuild_summary(conn, cfg, args):
    return "rebuilt %d days" % rebuild.rebuild(conn)


def audit_show(conn, cfg, args):
    create.get(conn, args.order)
    return "\n".join(audit.render(entry) for entry in audit.entries(conn, args.order))


def verify_books(conn, cfg, args):
    problems = verify.verify(conn)
    return "\n".join(problems) if problems else "The books are fine."


def purge_drafts(conn, cfg, args):
    ids = purge.purge_drafts(conn, args.before)
    text = "cancelled %d drafts" % len(ids)
    if ids:
        text += ": %s" % ", ".join(str(order_id) for order_id in ids)
    return text


def record_counts(conn, cfg, args):
    return stats.render(conn)
