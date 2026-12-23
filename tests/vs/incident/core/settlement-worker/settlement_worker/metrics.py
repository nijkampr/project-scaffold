"""Counters a dashboard reads from the health endpoint."""

#+ 2025-05-22 metrics: counters in memory
class Counters:
    def __init__(self):
        self.values = {}

    def add(self, name, amount=1):
        self.values[name] = self.values.get(name, 0) + amount

    def snapshot(self):
        return dict(sorted(self.values.items()))
#-

#+ 2025-11-05 metrics: the age of the oldest open job
def oldest_open(conn):
    row = conn.execute("SELECT job FROM jobs WHERE status = 'pending' ORDER BY rowid LIMIT 1").fetchone()
    return row[0] if row else None
#-

#+ 2026-02-12 metrics: open jobs per merchant
def open_by_merchant(conn):
    query = "SELECT merchant, COUNT(*) FROM jobs WHERE status = 'pending' GROUP BY merchant ORDER BY 2 DESC"
    return [tuple(row) for row in conn.execute(query)]
#-
