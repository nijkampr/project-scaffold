"""How many records there are of each kind."""
from ..db import migrations
from ..exchange.json_export import TABLES


def rows(conn):
    """(table, number of records) in the order of the export."""
    return [
        (table, conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0])
        for table, _ in TABLES
    ]


def render(conn):
    text = ["schema  %d" % migrations.version(conn)]
    text.extend("%s  %d" % row for row in rows(conn))
    return "\n".join(text)
