"""What staff paid out of their own pocket and get back: screws from the shop around the corner, a parking ticket."""
from toolhire.errors import HireError
from toolhire.rules import checks
from toolhire.store import audit, staff, till

STATES = ("asked", "approved", "refused", "paid")


def ask(conn, staff_id, cents, what, day):
    person = staff.get(conn, staff_id)
    checks.positive(cents, "the amount")
    what = checks.name(what, "a claim: what it was for")
    new = conn.execute("INSERT INTO claims (staff_id, date, cents, what, state) VALUES (?, ?, ?, ?, 'asked')",
                       (person["id"], day.isoformat(), cents, what)).lastrowid
    audit.record(conn, "claim", new, "ask", staff=staff_id, amount=cents)
    return new


def get(conn, claim_id):
    row = conn.execute("SELECT c.*, p.name AS name FROM claims c JOIN staff p ON p.id = c.staff_id WHERE c.id = ?",
                       (claim_id,)).fetchone()
    if row is None:
        raise HireError("no claim %s" % claim_id)
    return row


def _move(conn, claim_id, expected, state):
    claim = get(conn, claim_id)
    if claim["state"] != expected:
        raise HireError("claim %s is %s, not %s" % (claim_id, claim["state"], expected))
    conn.execute("UPDATE claims SET state = ? WHERE id = ?", (state, claim_id))
    audit.record(conn, "claim", claim_id, state, state=state)
    return claim


def approve(conn, claim_id, by):
    """Nobody approves what they asked for themselves."""
    staff.get(conn, by)
    if get(conn, claim_id)["staff_id"] == by:
        raise HireError("somebody else has to approve claim %s" % claim_id)
    _move(conn, claim_id, "asked", "approved")


def refuse(conn, claim_id):
    _move(conn, claim_id, "asked", "refused")


def pay_out(conn, claim_id, day):
    """In cash, so it goes into the till as an expense in the same step."""
    claim = _move(conn, claim_id, "approved", "paid")
    till.enter(conn, "expense", claim["cents"], day, "claim %d %s" % (claim_id, claim["name"]))


def listing(conn, state=None):
    sql = "SELECT c.*, p.name AS name FROM claims c JOIN staff p ON p.id = c.staff_id %s ORDER BY c.date, c.id"
    if state is None:
        return conn.execute(sql % "").fetchall()
    checks.one_of(state, STATES, "the state")
    return conn.execute(sql % "WHERE c.state = ?", (state,)).fetchall()
