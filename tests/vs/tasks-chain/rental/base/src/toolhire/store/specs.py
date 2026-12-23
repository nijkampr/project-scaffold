"""What the counter is asked about a tool: weight, power, what it runs on, and the warnings that go with it."""
from toolhire.errors import HireError
from toolhire.rules import checks, layout
from toolhire.store import audit, tools

POWER = ("mains", "battery", "petrol", "diesel", "hand")
KEYS = ("weight_grams", "power", "watts", "noise_db", "size")


def set_values(conn, code, **values):
    """Only what is given changes; a tool without a sheet gets one."""
    tool = tools.get(conn, code)
    values = {key: value for key, value in values.items() if value is not None}
    if not values:
        raise HireError("nothing to write down")
    unknown = sorted(set(values) - set(KEYS))
    if unknown:
        raise HireError("no such field: %s" % ", ".join(unknown))
    if "power" in values:
        checks.one_of(values["power"], POWER, "the power")
    for key in ("weight_grams", "watts", "noise_db"):
        if key in values:
            checks.positive(values[key], key.replace("_", " "))
    conn.execute("INSERT OR IGNORE INTO tool_specs (tool_id) VALUES (?)", (tool["id"],))
    for key in sorted(values):
        conn.execute("UPDATE tool_specs SET %s = ? WHERE tool_id = ?" % key, (values[key], tool["id"]))
    audit.record(conn, "spec", tool["id"], "set", **values)


def get(conn, code):
    tool = tools.get(conn, code)
    return conn.execute("SELECT * FROM tool_specs WHERE tool_id = ?", (tool["id"],)).fetchone()


def warn(conn, code, text):
    """A warning said to every customer who takes this tool along."""
    tool = tools.get(conn, code)
    text = checks.name(text, "a warning: its text")
    new = conn.execute("INSERT INTO tool_warnings (tool_id, text) VALUES (?, ?)", (tool["id"], text)).lastrowid
    audit.record(conn, "warning", new, "add", tool=code)
    return new


def unwarn(conn, warning_id):
    changed = conn.execute("UPDATE tool_warnings SET withdrawn = 1 WHERE id = ? AND withdrawn = 0", (warning_id,)).rowcount
    if not changed:
        raise HireError("no warning %s" % warning_id)
    audit.record(conn, "warning", warning_id, "withdraw", withdrawn=1)


def warnings(conn, tool_id):
    return conn.execute("SELECT * FROM tool_warnings WHERE tool_id = ? AND withdrawn = 0 ORDER BY id",
                        (tool_id,)).fetchall()


def sheet(conn, code):
    """The lines of the sheet that goes along with a tool."""
    tool = tools.get(conn, code)
    spec = get(conn, code)
    lines = [layout.heading("%s  %s" % (tool["code"], tool["name"])), "group: %s" % tool["group_name"]]
    if spec is not None:
        if spec["weight_grams"]:
            lines.append("weight: %d.%d kg" % (spec["weight_grams"] // 1000, spec["weight_grams"] % 1000 // 100))
        for key, label in (("power", "power"), ("watts", "watts"), ("noise_db", "noise (dB)"), ("size", "size")):
            if spec[key]:
                lines.append("%s: %s" % (label, spec[key]))
        if spec["noise_db"] and spec["noise_db"] >= 80:
            lines.append("Wear ear protection.")
    for warning in warnings(conn, tool["id"]):
        lines.append("")
        lines.extend(layout.wrap("Warning: " + warning["text"]))
    return lines
