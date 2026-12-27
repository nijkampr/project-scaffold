"""What HR sends about the pickers: {"kind": "starter", "picker", "name", "hall", "agency", "from"} for a new one and
{"kind": "contract", "picker", "agency", "from"} for one whose contract changes. An agency of null is our own payroll."""
import logging

log = logging.getLogger("feed")


def take(conn, message):
    if message["kind"] == "starter":
        conn.execute("INSERT OR IGNORE INTO pickers (id, name, hall, agency) VALUES (?, ?, ?, ?)",
                     (message["picker"], message["name"], message["hall"], message.get("agency")))
        log.info("starter taken picker=%s hall=%s agency=%s from=%s", message["picker"], message["hall"],
                 message.get("agency") or "-", message["from"])
    elif message["kind"] == "contract":
        conn.execute("UPDATE pickers SET agency = ? WHERE id = ?", (message.get("agency"), message["picker"]))
        log.info("contract taken picker=%s agency=%s from=%s", message["picker"], message.get("agency") or "-",
                 message["from"])
