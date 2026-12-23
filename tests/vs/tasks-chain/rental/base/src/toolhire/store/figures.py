"""What the back office cost in a month: parts bought, fuel, claims paid and cash differences."""
from toolhire.rules import dates


def month_of(text):
    """"2026-05" as the first and the last day of that month."""
    first = dates.parse(text + "-01")
    following = dates.add_days(first, 31).replace(day=1)
    return first, dates.add_days(following, -1)


def _total(conn, sql, first, last):
    return conn.execute(sql, (first.isoformat(), last.isoformat())).fetchone()[0]


def of_month(conn, first, last):
    """[(what, cents)] in the order they are printed."""
    parts = _total(conn, "SELECT COALESCE(SUM(m.count * p.cost_cents), 0) FROM part_moves m JOIN parts p "
                         "ON p.id = m.part_id WHERE m.reason = 'received' AND m.date BETWEEN ? AND ?", first, last)
    fuel = _total(conn, "SELECT COALESCE(SUM(cents), 0) FROM vehicle_fuel WHERE date BETWEEN ? AND ?", first, last)
    claims = _total(conn, "SELECT COALESCE(SUM(cents), 0) FROM claims WHERE state = 'paid' AND date BETWEEN ? AND ?",
                    first, last)
    difference = _total(conn, "SELECT COALESCE(SUM(counted_cents - expected_cents), 0) FROM till_closings "
                              "WHERE date BETWEEN ? AND ?", first, last)
    return [("parts received", parts), ("fuel", fuel), ("claims paid", claims), ("till difference", difference)]
