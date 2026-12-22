"""Commands for upkeep: init, rebuild and the audit trail."""
from .. import audit
from ..db import migrations
from ..maintenance import rebuild
from ..orders import create


def init(conn, cfg, args):
    return "database ready, schema %d" % migrations.version(conn)


def rebuild_summary(conn, cfg, args):
    return "rebuilt %d days" % rebuild.rebuild(conn)


def audit_show(conn, cfg, args):
    create.get(conn, args.order)
    return "\n".join(audit.render(entry) for entry in audit.entries(conn, args.order))
