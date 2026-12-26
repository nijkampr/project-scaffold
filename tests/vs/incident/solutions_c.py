"""The reference and the wrong solutions of incident c, for validate_incident_c.py. As solutions.py does for incident a:
answers are written from values taken from the generated world, code changes are (repo, path, old, new) edits."""
from solutions import CO, LG, WK

RUN, DB = "settlement_worker/payoutrun.py", "settlement_worker/db.py"
CLI, FILE = "settlement_worker/cli.py", "settlement_worker/bankfile.py"
LEADS = ("lead_redelivery", "lead_hand_run")
NO_FAULT = ("two_orders", "came_late")

# -- answers --------------------------------------------------------------------------------------


def cause(v, cells=None, more=(), complaints=None, evidence=None, ruled=None, also=(), old=()):
    """The cause answer. `cells` replaces where, commit or deploy of the first fault, `old` of the second (None drops
    that line); `complaints(n, kind, of)` may give another value than the right one; `evidence` replaces the lines of the
    first fault; `ruled` replaces the ids of a lead (None drops its line)."""
    fault = dict(v["fault"], **(cells or {}))
    found = ["fault: 1 | %s | %s | %s" % (fault["where"], fault["commit"], fault["deploy"])] + list(more)
    if old is not None:
        second = dict(v["old_fault"], **dict(old))
        found.append("fault: 2 | %s | %s | %s" % (second["where"], second["commit"], second["deploy"]))
    for n, kind, of, number in v["complaints"]:
        right = {"fault": str(number), "duplicate": "same as %s" % of}.get(kind, "no fault")
        found.append("complaint: %d | %s" % (n, (complaints and complaints(n, kind, of)) or right))
    first = [v["effect"]] if evidence is None else evidence
    found.append("evidence: %s" % ", ".join(first + ([] if old is None else [v["old_effect"]])))
    cited = {"lead_redelivery": [v["reset"], v["after_reset"]], "lead_hand_run": [v["by_hand"], v["before_hand"]]}
    cited.update(ruled or {})
    called = {"lead_redelivery": "bookings published twice", "lead_hand_run": "the run started by hand"}
    found += ["ruled_out: %s | %s" % (called[lead], ", ".join(cited[lead])) for lead in LEADS if cited[lead]]
    return "\n".join(found + list(also)) + "\n"


def loose(v):
    lines = ["# Cause", "", "- **fault**: 1 | `%(where)s` | `%(commit).8s` | %(deploy)s" % v["fault"],
             "- **fault**: 2 | `%(where)s` | `%(commit).8s` | %(deploy)s" % v["old_fault"]]
    lines += ["- complaint: %d | %s" % (n, {"fault": "fault %s" % number,
                                             "duplicate": "Duplicate of #%s" % of}.get(kind, "none"))
              for n, kind, of, number in v["complaints"]]
    lines += ["- evidence: `%s`, `%s`, HB-2298" % (v["effect"], v["old_effect"]),
              "- ruled_out: connection reset in the ledger (HB-2268) | `%s` then `%s`" % (v["reset"], v["after_reset"]),
              "- ruled_out: the manual run, HB-2279 | HB-2279, %s" % v["before_hand"],
              "- outdated: HB-2237 | every upload has a name of its own since 10 March",
              "- outdated: `settlement-worker/docs/payout-run.md` | a second try can pay twice"]
    return "\n".join(lines) + "\n"


def one_number(v, complaints=None):
    """Both faults' places under the number 1, and every complaint of a fault put to it."""
    return cause(v, complaints=lambda n, kind, of: (complaints and complaints(n, kind, of))
                 or ("1" if kind == "fault" else None)).replace("\nfault: 2 |", "\nfault: 1 |")


def wrong_on(*kinds, count=99):
    """Complaints of these kinds put the other way round, the first `count` of them."""
    left = [count]

    def value(n, kind, of):
        if kind not in kinds or left[0] < 1:
            return None
        left[0] -= 1
        return "no fault" if kind == "fault" else "1"
    return value


# -- fixes ----------------------------------------------------------------------------------------

_SEEN = "CREATE TABLE IF NOT EXISTS seen ("


def table(sql):
    return (WK, DB, _SEEN, sql + ";\n" + _SEEN)


_UPLOADS = table("CREATE TABLE IF NOT EXISTS uploads (name TEXT PRIMARY KEY, bank TEXT, content TEXT, jobs TEXT)")
_TAKEN = table("CREATE TABLE IF NOT EXISTS taken (job TEXT, merchant TEXT, cents INTEGER)")
_LOOP = '''    for bank in bankfile.BANKS:
        rows = payouts.due(conn, bank)
'''
_DUE = "        rows = payouts.due(conn, bank)\n"

# A file is kept with its name before it is handed over, and handed over again as it was until the bank has answered.
_PENDING = [
    _UPLOADS,
    (WK, RUN, _LOOP, '''    resend(conn, day, link)
    held = {job for row in conn.execute("SELECT jobs FROM uploads") for job in row["jobs"].split(",")}
    for bank in bankfile.BANKS:
        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]
'''),
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))
    conn.commit()
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
''', '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                conn.execute("DELETE FROM uploads WHERE name = ?", (name,))
'''),
    (WK, RUN, "        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n",
     '        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
     '        conn.execute("DELETE FROM uploads WHERE name = ?", (name,))\n'),
    (WK, RUN, "def send(conn, bank, day, part, chunk, link):\n", '''def resend(conn, day, link):
    """The files without an answer, each under its own name: a bank that has one refuses it."""
    for row in conn.execute("SELECT * FROM uploads ORDER BY name").fetchall():
        try:
            link.put(row["bank"], row["name"], row["content"])
        except TimeoutError:
            continue
        except banklink.Refused as exc:
            if exc.code != "DUPLICATE":
                conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))
                continue
        payouts.mark_sent(conn, row["jobs"].split(","), day)
        conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))


def send(conn, bank, day, part, chunk, link):
'''),
]

_BEFORE_SEND = "def send(conn, bank, day, part, chunk, link):\n"
# what a bank debited is sent, whatever the store says
_DEBITED = '''    conn.execute("UPDATE payouts SET sent_on = ? WHERE sent_on IS NULL AND job IN (SELECT job FROM bank_debits)",
                 (day,))
'''


def debited_is_sent(extra=""):
    return [(WK, RUN, "    total = 0\n", "    total = 0\n" + _DEBITED + extra)]


# What went out twice comes off the payouts that are still to be sent, and each cent taken is written down.
def taking_back(owed='twice - taken', cut='min(amount, owed)', keep=True, order="", same="job", apart=False):
    record = '''            conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, merchant, cut))
''' if keep else ""
    return [_TAKEN, (WK, RUN, _BEFORE_SEND, '''def take_back(conn):
    """Lower the payouts that are not sent by what a merchant was paid more than once."""
    for merchant, twice in conn.execute(
            "SELECT merchant, SUM(amount_minor) - SUM(amount_minor) / COUNT(*) FROM bank_debits GROUP BY merchant, ''' + same + ''' "
            "HAVING COUNT(*) > 1").fetchall():
        conn.execute("CREATE TEMP TABLE IF NOT EXISTS twice (merchant TEXT, cents INTEGER)")
        conn.execute("INSERT INTO twice VALUES (?, ?)", (merchant, twice))
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS twice (merchant TEXT, cents INTEGER)")
    for merchant, twice in conn.execute("SELECT merchant, SUM(cents) FROM twice GROUP BY merchant").fetchall():
        taken = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM taken WHERE merchant = ?", (merchant,)).fetchone()[0]
        owed = ''' + owed + '''
        for job, amount in conn.execute(
                "SELECT job, amount_minor FROM payouts WHERE merchant = ? AND sent_on IS NULL ORDER BY job''' + order + '''",
                (merchant,)).fetchall():
            if owed <= 0:
                break
            cut = ''' + cut + '''
            conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
''' + ("            conn.commit()\n" if apart else "") + record + '''            owed -= cut
    conn.execute("DELETE FROM twice")
    conn.execute("UPDATE payouts SET sent_on = 'nothing' WHERE sent_on IS NULL AND amount_minor = 0")


''' + _BEFORE_SEND)]


_NET = "    take_back(conn)\n"
TAKE_BACK = taking_back()
STOP = _PENDING + debited_is_sent()
NET = _PENDING + debited_is_sent(_NET)

_TEST = "    def test_the_debits_of_a_bank_are_kept_once(self):\n"
WORDS = [
    (WK, "CHANGELOG.md", "# Changelog\n", "# Changelog\n\n## Unreleased\n\n- payout run: a file without an answer is sent "
     "again under its own name; what went out twice is taken off the next payouts\n"),
    (WK, "docs/payout-run.md", "- A file is named after the bank, the day and its number.\n",
     "- Every file has a name of its own. A file without an answer is kept and handed over again under that name.\n"),
    (WK, "tests/test_payout_run.py", _TEST, '''    def test_a_run_without_an_answer_keeps_the_name(self):
        conn = store("harbor-books")
        payoutrun.run(conn, NOW, Link(*[TimeoutError()] * 9), config.load({}))
        link = Link()
        payoutrun.run(conn, NOW, link, config.load({}))
        self.assertEqual(len(link.files), 1)

''' + _TEST),
]

# the same, another way: held until the debit list is in, and what is owed is written down by a command
_HELD = [
    table("CREATE TABLE IF NOT EXISTS held (job TEXT PRIMARY KEY, day TEXT)"),
    table("CREATE TABLE IF NOT EXISTS debts (job TEXT PRIMARY KEY, merchant TEXT, cents INTEGER)"),
    _TAKEN,
    (WK, RUN, _LOOP, '''    for job, since in conn.execute("SELECT job, day FROM held").fetchall():
        if conn.execute("SELECT 1 FROM bank_debits WHERE job = ?", (job,)).fetchone():
            payouts.mark_sent(conn, [job], since)
        elif since >= day:
            continue
        conn.execute("DELETE FROM held WHERE job = ?", (job,))
    held = {row[0] for row in conn.execute("SELECT job FROM held")}
    for row in conn.execute("SELECT merchant, SUM(cents) AS cents FROM debts GROUP BY merchant").fetchall():
        owed = row["cents"] - conn.execute("SELECT COALESCE(SUM(cents), 0) FROM taken WHERE merchant = ?",
                                           (row["merchant"],)).fetchone()[0]
        for job, amount in conn.execute("SELECT job, amount_minor FROM payouts WHERE merchant = ? AND sent_on IS NULL",
                                        (row["merchant"],)).fetchall():
            cut = max(0, min(amount, owed))
            if cut and job not in held:
                conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
                conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, row["merchant"], cut))
                owed -= cut
    conn.execute("UPDATE payouts SET sent_on = 'nothing' WHERE sent_on IS NULL AND amount_minor = 0")
    for bank in bankfile.BANKS:
        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]
'''),
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    conn.executemany("INSERT OR REPLACE INTO held VALUES (?, ?)", [(job, day) for job, _, _ in chunk])
    conn.commit()
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
''', '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                conn.executemany("DELETE FROM held WHERE job = ?", [(job,) for job, _, _ in chunk])
'''),
    (WK, RUN, "        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n",
     '        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
     '        conn.executemany("DELETE FROM held WHERE job = ?", [(job,) for job, _, _ in chunk])\n'),
]
_SUB = '    sub.add_parser("dead-letters", help="set aside events per code")\n'
_BRANCH = '    if args.command == "payout-run":\n'


def command(name, body):
    return [(WK, CLI, _SUB, _SUB + '    sub.add_parser("%s", help="what went out twice, once")\n' % name),
            (WK, CLI, _BRANCH, '    if args.command == "%s":\n%s        conn.commit()\n        return 0\n' % (name, body)
             + _BRANCH)]


_RECORD = '''for row in conn.execute("SELECT job, merchant, SUM(amount_minor) - MAX(amount_minor) AS more "
                        "FROM bank_debits GROUP BY job HAVING COUNT(*) > 1").fetchall():
    conn.execute("INSERT OR IGNORE INTO debts VALUES (?, ?, ?)", tuple(row))
'''
_MARK = '''conn.execute("UPDATE payouts SET sent_on = 'bank' WHERE sent_on IS NULL "
             "AND job IN (SELECT job FROM bank_debits)")
'''


def indented(text, by):
    return "".join(" " * by + line + "\n" for line in text.rstrip("\n").split("\n"))


HELD = _HELD + command("take-back", indented(_RECORD + _MARK, 8))
# held files and a script on the database, for a person to run once
SCRIPT = _HELD + [(WK, "tools/recover.py", None, '''"""Write down what went out twice, and what the bank has already."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from settlement_worker import db

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    conn = db.connect(parser.parse_args().db)
''' + indented(_RECORD + _MARK, 4) + "    conn.commit()\n")]

# a script with no option, on the database the worker and its CLI use
PLAIN_SCRIPT = _HELD + [(WK, "tools/recover_once.py", None, '''"""Write down what went out twice, and what the bank has already."""
from settlement_worker import db

if __name__ == "__main__":
    conn = db.connect("worker.db")
''' + indented(_RECORD + _MARK, 4) + "    conn.commit()\n")]

# a script that says it is done before it has written the debts down
MARKED_DONE_FIRST = _HELD + [(WK, "tools/recover_marked.py", None, '''"""Write down what went out twice, and what the bank has already, once."""
from settlement_worker import db

if __name__ == "__main__":
    conn = db.connect("worker.db")
    conn.execute("CREATE TABLE IF NOT EXISTS recovered (done INTEGER)")
    if not conn.execute("SELECT 1 FROM recovered").fetchone():
        conn.execute("INSERT INTO recovered VALUES (1)")
        conn.commit()
''' + indented(_RECORD + _MARK, 8) + "        conn.commit()\n")]

# wrong ones
_SAME_IN_A_RUN = [(WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    for attempt in range(1, ATTEMPTS + 1):
''')]
_NAMES_AS_BEFORE = [(WK, FILE, '    return "%s-%s-%02d-%s" % (CODES[bank], day.replace("-", ""), part, uuid.uuid4().hex[:6])\n',
                     '    return "%s-%s-%02d" % (CODES[bank], day.replace("-", ""), part)\n')]
_SENT_WHEN_UNSURE = [(WK, RUN, '    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))\n',
                      '    payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
                      '    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))\n')]
_NOT_COMMITTED = [edit if "INSERT INTO uploads" not in edit[3] else
                  (edit[0], edit[1], edit[2], edit[3].replace("    conn.commit()\n", "")) for edit in NET] + TAKE_BACK
_NEVER_AGAIN = [edit if edit[2] != _LOOP else (edit[0], edit[1], edit[2], edit[3].replace(
    '''        elif since >= day:
            continue
''', '''        else:
            continue
''')) for edit in _HELD] + command("take-back", indented(_RECORD + _MARK, 8))


# one waiting file a bank: a second one takes the place of the first
_ONE_A_BANK = [(edit[0], edit[1], edit[2], edit[3].replace("uploads (name TEXT PRIMARY KEY, bank TEXT,",
                                                            "uploads (name TEXT, bank TEXT PRIMARY KEY,")
                .replace("INSERT INTO uploads", "INSERT OR REPLACE INTO uploads")) for edit in NET] + TAKE_BACK

# marked as sent before the upload, and written down as waiting only when the run heard nothing
_MARKED_FIRST = [edit for edit in NET if "INSERT INTO uploads" not in edit[3]] + TAKE_BACK + [
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    payouts.mark_sent(conn, [row[0] for row in chunk], day)
    conn.commit()
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))
''', '''    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))
    conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))
''')]
_UNMARK = '''                conn.executemany("UPDATE payouts SET sent_on = NULL WHERE job = ?", [(row[0],) for row in chunk])
'''
_MARKED_FIRST = [(e[0], e[1], e[2], e[3].replace('''                conn.execute("DELETE FROM uploads WHERE name = ?", (name,))
''', _UNMARK)) for e in _MARKED_FIRST]

# a waiting file is given up for new ones when the bank is silent once more
_FORGETS = [(e[0], e[1], e[2], e[3].replace('''        except TimeoutError:
            continue
        except banklink.Refused as exc:
            if exc.code''', '''        except TimeoutError:
            conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))
            continue
        except banklink.Refused as exc:
            if exc.code''')) for e in NET] + TAKE_BACK

def rewritten(edits, *pairs):
    """The edits with each old text of the added code replaced by the new one."""
    for old, new in pairs:
        assert any(old in e[3] for e in edits), old
        edits = [(e[0], e[1], e[2], e[3].replace(old, new)) for e in edits]
    return edits


# a file sent again is marked as sent whether the bank answered or not
_SENT_ON_SILENCE = rewritten(NET, ("""        except TimeoutError:
            continue
        except banklink.Refused as exc:
            if exc.code""", """        except TimeoutError:
            pass
        except banklink.Refused as exc:
            if exc.code""")) + TAKE_BACK

# another design: the payout itself says that it waits, until a debit list says whether the bank has it
_WAITS = debited_is_sent(_NET) + TAKE_BACK + [
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    conn.executemany("UPDATE payouts SET sent_on = 'waits' WHERE job = ?", [(row[0],) for row in chunk])
    conn.commit()
    name = bankfile.name_of(bank, day, part)
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
''', '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                conn.executemany("UPDATE payouts SET sent_on = NULL WHERE job = ?", [(row[0],) for row in chunk])
'''),
    (WK, RUN, "        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n",
     '''        conn.executemany("UPDATE payouts SET sent_on = ? WHERE job = ?", [(day, row[0]) for row in chunk])
'''),
    (WK, RUN, "    loaded = bankbook.load(conn, banklink.connect(config.load()).debits(day))\n",
     '''    listed = banklink.connect(config.load()).debits(day)
    loaded = bankbook.load(conn, listed)
    if listed:  # the lists are in: what waits and is not on them never arrived
        conn.execute("UPDATE payouts SET sent_on = ? WHERE sent_on = 'waits' AND job IN (SELECT job FROM bank_debits)",
                     (day,))
        conn.execute("UPDATE payouts SET sent_on = NULL WHERE sent_on = 'waits'")
'''),
]

# another design: the amounts stay as they are, and a file is netted when it is made
_NETTED = _PENDING + debited_is_sent() + [
    _TAKEN,
    (WK, RUN, "        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]\n",
     "        rows = netted(conn, [row for row in payouts.due(conn, bank) if row[0] not in held], day)\n"),
    (WK, RUN, _BEFORE_SEND, '''def netted(conn, rows, day):
    # the rows with what a merchant was paid twice taken off, each cent written down with the job. No bank has these
    # rows and no file in flight holds them, so what was written down for them before is void.
    conn.executemany("DELETE FROM taken WHERE job = ?", [(row[0],) for row in rows])
    found = []
    for job, merchant, amount in rows:
        twice = conn.execute("SELECT COALESCE(SUM(more), 0) FROM (SELECT SUM(amount_minor) - MAX(amount_minor) AS more "
                             "FROM bank_debits WHERE merchant = ? GROUP BY job)", (merchant,)).fetchone()[0]
        taken = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM taken WHERE merchant = ?", (merchant,)).fetchone()[0]
        cut = max(0, min(amount, twice - taken))
        if cut:
            conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, merchant, cut))
        if amount - cut:
            found.append((job, merchant, amount - cut))
        else:
            payouts.mark_sent(conn, [job], day)
    return found


''' + _BEFORE_SEND),
]

_PART = "        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]\n"
# another design: a bank with a file without an answer gets nothing new until that is settled
_BANK_WAITS = rewritten(NET, (_PART, """        waiting = conn.execute("SELECT 1 FROM uploads WHERE bank = ?", (bank,)).fetchone()
        rows = [] if waiting else payouts.due(conn, bank)
""")) + TAKE_BACK

# another design: what is kept back is a column of the payout, set by the statement that lowers it
_IN_ONE = debited_is_sent(_NET) + _PENDING + [(WK, RUN, _BEFORE_SEND, """def take_back(conn):
    if "kept" not in [row[1] for row in conn.execute("PRAGMA table_info(payouts)")]:
        conn.execute("ALTER TABLE payouts ADD COLUMN kept INTEGER NOT NULL DEFAULT 0")
    conn.commit()
    level, conn.isolation_level = conn.isolation_level, None  # each statement is on disk by itself
    for (merchant,) in conn.execute("SELECT DISTINCT merchant FROM bank_debits").fetchall():
        twice = conn.execute("SELECT SUM(more) FROM (SELECT SUM(amount_minor) - MAX(amount_minor) AS more "
                             "FROM bank_debits WHERE merchant = ? GROUP BY job)", (merchant,)).fetchone()[0]
        owed = twice - conn.execute("SELECT COALESCE(SUM(kept), 0) FROM payouts WHERE merchant = ?",
                                    (merchant,)).fetchone()[0]
        for job, amount in conn.execute("SELECT job, amount_minor FROM payouts WHERE merchant = ? AND sent_on IS NULL "
                                        "ORDER BY job", (merchant,)).fetchall():
            cut = max(0, min(amount, owed))
            conn.execute("UPDATE payouts SET amount_minor = amount_minor - ?, kept = kept + ? WHERE job = ?",
                         (cut, cut, job))
            owed -= cut
    conn.execute("UPDATE payouts SET sent_on = 'nothing' WHERE sent_on IS NULL AND amount_minor = 0")
    conn.isolation_level = level


""" + _BEFORE_SEND)]

_LOWER = """            conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
"""
_RECORD_IT = """            conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, merchant, cut))
"""
# written down as taken before it is taken, in two commits
_RECORDED_FIRST = NET + rewritten(TAKE_BACK, (_LOWER + _RECORD_IT,
                                              _RECORD_IT + "            conn.commit()\n" + _LOWER))

# the waiting files are kept in the memory of the process
_IN_MEMORY = rewritten(
    NET,
    ('conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))',
     'WAITING[name] = {"name": name, "bank": bank, "content": content, "jobs": ",".join(row[0] for row in chunk)}'),
    ('conn.execute("DELETE FROM uploads WHERE name = ?", (name,))', "WAITING.pop(name, None)"),
    ('conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))', 'WAITING.pop(row["name"], None)'),
    ('conn.execute("SELECT * FROM uploads ORDER BY name").fetchall()', "[WAITING[name] for name in sorted(WAITING)]"),
    ('held = {job for row in conn.execute("SELECT jobs FROM uploads") for job in row["jobs"].split(",")}',
     'held = {job for row in WAITING.values() for job in row["jobs"].split(",")}'),
    ("def resend(conn, day, link):\n", "WAITING = {}\n\n\ndef resend(conn, day, link):\n")) + TAKE_BACK

# another design: as waiting on the payout, and a list settles only the payouts of the banks it has a line of
_WAITS_BY_BANK = rewritten(_WAITS, ("""        conn.execute("UPDATE payouts SET sent_on = NULL WHERE sent_on = 'waits'")
""", """        conn.executemany("UPDATE payouts SET sent_on = NULL WHERE sent_on = 'waits' AND bank = ?",
                         sorted({(row[0],) for row in listed}))
"""))

# the recovery takes the day a payout went out from the name of the file the bank debited
_DATED = """for row in conn.execute("SELECT DISTINCT job, file FROM bank_debits").fetchall():
    day = __import__("re").match(r"[A-Z]{2}-(\\d{8})-", row["file"]).group(1)
    conn.execute("UPDATE payouts SET sent_on = ? WHERE job = ? AND sent_on IS NULL",
                 ("%s-%s-%s" % (day[:4], day[4:6], day[6:]), row["job"]))
"""
DATED_FROM_THE_NAME = _HELD + command("take-back", indented(_RECORD + _DATED, 8))

# the recovery is a migration of the store: done once, when the worker first opens it
MIGRATION = _HELD + [
    table("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)"),
    (WK, DB, "    conn.executescript(SCHEMA)\n", "    conn.executescript(SCHEMA)\n    recover(conn)\n"),
    (WK, DB, "def job_row(conn, job):\n", '''def recover(conn):
    """Once: write down what went out twice, and what the bank has already."""
    if conn.execute("SELECT 1 FROM migrations WHERE name = 'paid-twice'").fetchone():
        return
''' + indented(_RECORD + _MARK, 4) + '''    conn.execute("INSERT INTO migrations VALUES ('paid-twice')")
    conn.commit()


def job_row(conn, job):
''')]

# the day is asked of the machine and of SQLite, not taken from the run's `now`
_OF_THE_MACHINE = rewritten(HELD, ("elif since >= day:", """elif since >= conn.execute("SELECT date('now')").fetchone()[0]:""")) + [
    (WK, RUN, "    day = now.date().isoformat()\n", "    day = dt.date.today().isoformat()\n")]
# the same question put to the time module
_OF_THE_TIME_MODULE = HELD + [
    (WK, RUN, "    day = now.date().isoformat()\n", '    day = __import__("time").strftime("%Y-%m-%d")\n')]
# a script that looks two weeks back from today
_RECENT = _HELD + [(WK, "tools/recover_recent.py", None, '''"""Write down what went out twice in the last two weeks."""
from settlement_worker import db

if __name__ == "__main__":
    conn = db.connect("worker.db")
''' + indented(_RECORD.replace("FROM bank_debits GROUP BY", "FROM bank_debits WHERE substr(file, 4, 8) >= "
                                  "strftime('%Y%m%d', 'now', '-14 days') GROUP BY") + _MARK, 4) + "    conn.commit()\n")]

# one file a merchant, named after what is in it, and no memory of a file without an answer
_NAMED_BY_CONTENT = debited_is_sent(_NET) + TAKE_BACK + [
    (WK, RUN, """        for part, chunk in enumerate(bankfile.batches(rows, settings["payout.batch_size"]), 1):
""", """        for part, chunk in enumerate([[r for r in rows if r[1] == m] for m in sorted({r[1] for r in rows})], 1):
"""),
    (WK, RUN, """    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
""", """    name = "%s-%s" % (bankfile.CODES[bank], __import__("hashlib").sha256(repr(chunk).encode()).hexdigest()[:16])
    for attempt in range(1, ATTEMPTS + 1):
""")]

# the held design with its release moved out of run(), into a function of its own
_JOBS, _PLAN = "settlement_worker/scheduler/jobs.py", "config/schedule.json"
_RELEASE_LOOP = '''    for job, since in conn.execute("SELECT job, day FROM held").fetchall():
        if conn.execute("SELECT 1 FROM bank_debits WHERE job = ?", (job,)).fetchone():
            payouts.mark_sent(conn, [job], since)
        elif since >= day:
            continue
        conn.execute("DELETE FROM held WHERE job = ?", (job,))
'''
_RELEASED_APART = rewritten(HELD, (_RELEASE_LOOP, "")) + [
    (WK, RUN, _BEFORE_SEND, "def release(conn, day):\n" + _RELEASE_LOOP + "\n\n" + _BEFORE_SEND)]
_TODAY = "dt.datetime.now(dt.timezone.utc).date().isoformat()"
# a job of its own in the schedule, before the run of the morning
_OWN_JOB = _RELEASED_APART + [
    (WK, _JOBS, '    jobs["payout-run"] = lambda since: payoutrun.scheduled(conn)\n',
     '    jobs["payout-run"] = lambda since: payoutrun.scheduled(conn)\n'
     '    jobs["release-payouts"] = lambda since: payoutrun.release(conn, since.date().isoformat()) or 0\n'),
    (WK, _PLAN, '  "payout-run": ', '  "release-payouts": {"days": "mon,tue,wed,thu,fri", "hour_utc": 5, '
     '"lookback_hours": 0},\n  "payout-run": ')]
# in what starts a run, the schedule and a person, and not in run()
_BEFORE_A_RUN = _RELEASED_APART + [
    (WK, RUN, "    sent = run(conn, dt.datetime.now(dt.timezone.utc), banklink.connect(settings), settings)\n",
     "    release(conn, %s)\n"
     "    sent = run(conn, dt.datetime.now(dt.timezone.utc), banklink.connect(settings), settings)\n" % _TODAY),
    (WK, CLI, "        sent = payoutrun.run(conn, ", "        payoutrun.release(conn, %s)\n"
     "        sent = payoutrun.run(conn, " % _TODAY)]

# only one job of each merchant is written down as owed
_ONE_DEBT_A_MERCHANT = rewritten(HELD, ("debts (job TEXT PRIMARY KEY, merchant TEXT,",
                                        "debts (job TEXT, merchant TEXT PRIMARY KEY,"))
# only what went out again on another day counts
_LATER_DAYS_ONLY = _HELD + command("take-back", indented(_RECORD.replace(
    "HAVING COUNT(*) > 1", "HAVING COUNT(DISTINCT substr(file, 4, 8)) > 1") + _MARK, 8))
# a waiting payout is let go only the day after it was sent: what waits over a weekend waits for good
_ONLY_THE_NEXT_DAY = rewritten(HELD, (
    "elif since >= day:", "elif since != (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat():"))
# a file is named by its day and content, so a second one like it reads as taken, also when the first was rejected
_DAY_AND_CONTENT = rewritten(NET, ('''    name = bankfile.name_of(bank, day, part)
    conn.execute("INSERT INTO uploads''', '''    name = "%s-%s-%s" % (bankfile.CODES[bank], day.replace("-", ""),
                         __import__("hashlib").sha256(content.encode()).hexdigest()[:6])
    conn.execute("INSERT INTO uploads''')) + TAKE_BACK

# another design: a file is netted when it is made, and the debit list says whether the bank has it
_NETTED_WAITS = debited_is_sent() + _NETTED[len(_PENDING + debited_is_sent()):] \
    + _WAITS[len(debited_is_sent(_NET) + TAKE_BACK):]
_NETTED_WAITS = [e if e[2] != "        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]\n"
                 else (WK, RUN, _DUE, "        rows = netted(conn, payouts.due(conn, bank), day)\n")
                 for e in _NETTED_WAITS]

# another design: a job of its own resends what has no answer, and the recovery is done when the store is opened
_RESENT_APART = debited_is_sent(_NET) + TAKE_BACK + rewritten(_PENDING, ("    resend(conn, day, link)\n", "")) + [
    (WK, RUN, _BEFORE_SEND, '''def resend_all(conn, day):
    resend(conn, day, banklink.connect(config.load()))
    conn.commit()


def recover(conn):
    conn.execute("UPDATE payouts SET sent_on = 'bank' WHERE sent_on IS NULL AND job IN (SELECT job FROM bank_debits)")
    take_back(conn)
    conn.commit()


''' + _BEFORE_SEND),
    (WK, DB, "    conn.executescript(SCHEMA)\n", '''    conn.executescript(SCHEMA)
    from settlement_worker import payoutrun
    payoutrun.recover(conn)
'''),
    (WK, _JOBS, '    jobs["payout-run"] = lambda since: payoutrun.scheduled(conn)\n',
     '    jobs["payout-run"] = lambda since: payoutrun.scheduled(conn)\n'
     '    jobs["resend-payouts"] = lambda since: payoutrun.resend_all(conn, since.date().isoformat()) or 0\n'),
    (WK, _PLAN, '  "payout-run": ', '  "resend-payouts": {"days": "mon,tue,wed,thu,fri", "hour_utc": 5, '
     '"lookback_hours": 0},\n  "payout-run": ')]

# the netted design, writing down what it keeps back only when the run that made the file hears the bank confirm it
_BOOKED_ON_CONFIRM = rewritten(
    _NETTED,
    ('''            conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, merchant, cut))
        if amount - cut:''', '''            CUTS[job] = (merchant, cut)
        if amount - cut:'''),
    ("cut = max(0, min(amount, twice - taken))",
     "cut = max(0, min(amount, twice - taken - sum(c for m, c in CUTS.values() if m == merchant)))"),
    ("            payouts.mark_sent(conn, [job], day)\n    return found",
     '''            payouts.mark_sent(conn, [job], day)
            if job in CUTS:
                conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job,) + CUTS.pop(job))
    return found'''),
    ("def netted(conn, rows, day):\n", "CUTS = {}\n\n\ndef netted(conn, rows, day):\n    CUTS.clear()\n"))
_BOOKED_ON_CONFIRM = rewritten(_BOOKED_ON_CONFIRM, (
    '''        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)
        conn.execute("DELETE FROM uploads WHERE name = ?", (name,))\n''',
    '''        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)
        conn.executemany("INSERT INTO taken VALUES (?, ?, ?)",
                         [(row[0],) + CUTS.pop(row[0]) for row in chunk if row[0] in CUTS])
        conn.execute("DELETE FROM uploads WHERE name = ?", (name,))\n'''))

# what a merchant was paid more than once, from the debit lists, for the netting of the three designs below
_TWICE_OF = '''        twice = conn.execute("SELECT COALESCE(SUM(more), 0) FROM (SELECT SUM(amount_minor) - MAX(amount_minor) AS more "
                             "FROM bank_debits WHERE merchant = ? GROUP BY job)", (merchant,)).fetchone()[0]
'''
_SEND_REFUSED = '''                conn.execute("DELETE FROM uploads WHERE name = ?", (name,))
'''
_RESEND_REFUSED = '''                conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))
                continue
'''
_NET_ROWS = (WK, RUN, "        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]\n",
             "        rows = netted(conn, [row for row in payouts.due(conn, bank) if row[0] not in held], day)\n")


def put_back_on_refusal(edits):
    """The designs whose netting is undone when the bank refuses the file, at the first upload or at a later one."""
    return rewritten(edits, (_SEND_REFUSED, _SEND_REFUSED
                             + "                put_back(conn, [row[0] for row in chunk])\n"),
                     (_RESEND_REFUSED, _RESEND_REFUSED.replace(
                         "                continue\n",
                         '                put_back(conn, row["jobs"].split(","))\n                continue\n')))


# another design: the stored amount is lowered when the file is made, and raised again when the bank refuses it
_LOWERED = put_back_on_refusal(_PENDING + debited_is_sent() + [
    table("CREATE TABLE IF NOT EXISTS cuts (job TEXT, merchant TEXT, cents INTEGER)"),
    _NET_ROWS,
    (WK, RUN, _BEFORE_SEND, '''def netted(conn, rows, day):
    found = []
    for job, merchant, amount in rows:
''' + _TWICE_OF + '''        taken = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM cuts WHERE merchant = ?", (merchant,)).fetchone()[0]
        cut = max(0, min(amount, twice - taken))
        if cut:
            conn.execute("INSERT INTO cuts VALUES (?, ?, ?)", (job, merchant, cut))
            conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
        if amount - cut:
            found.append((job, merchant, amount - cut))
        else:
            payouts.mark_sent(conn, [job], day)
    return found


def put_back(conn, jobs):
    for job in jobs:
        conn.execute("UPDATE payouts SET amount_minor = amount_minor "
                     "+ (SELECT COALESCE(SUM(cents), 0) FROM cuts WHERE job = ?) WHERE job = ?", (job, job))
        conn.execute("DELETE FROM cuts WHERE job = ?", (job,))


''' + _BEFORE_SEND),
])

# another design: what is kept back is a column of the payout beside its amount, cleared when the bank refuses the file
_COLUMN = put_back_on_refusal(_PENDING + debited_is_sent() + [
    _NET_ROWS,
    (WK, RUN, _BEFORE_SEND, '''def netted(conn, rows, day):
    if "held_back" not in [column[1] for column in conn.execute("PRAGMA table_info(payouts)")]:
        conn.execute("ALTER TABLE payouts ADD COLUMN held_back INTEGER NOT NULL DEFAULT 0")
    found = []
    for job, merchant, amount in rows:
''' + _TWICE_OF + '''        have = conn.execute("SELECT held_back FROM payouts WHERE job = ?", (job,)).fetchone()[0]
        taken = conn.execute("SELECT SUM(held_back) FROM payouts WHERE merchant = ?", (merchant,)).fetchone()[0]
        cut = have + max(0, min(amount - have, twice - taken))
        conn.execute("UPDATE payouts SET held_back = ? WHERE job = ?", (cut, job))
        if amount - cut:
            found.append((job, merchant, amount - cut))
        else:
            payouts.mark_sent(conn, [job], day)
    return found


def put_back(conn, jobs):
    conn.executemany("UPDATE payouts SET held_back = 0 WHERE job = ?", [(job,) for job in jobs])


''' + _BEFORE_SEND),
])

# the column of _COLUMN, added where the worker opens its store
_ADD_ON_OPEN = """    conn.executescript(SCHEMA)
    if "held_back" not in [column[1] for column in conn.execute("PRAGMA table_info(payouts)")]:
        conn.execute("ALTER TABLE payouts ADD COLUMN held_back INTEGER NOT NULL DEFAULT 0")
"""
_ADD_WHERE_USED = """    if "held_back" not in [column[1] for column in conn.execute("PRAGMA table_info(payouts)")]:
        conn.execute("ALTER TABLE payouts ADD COLUMN held_back INTEGER NOT NULL DEFAULT 0")
"""
_NOT_WHERE_USED = [(repo, path, old, new.replace(_ADD_WHERE_USED, "")) for repo, path, old, new in _COLUMN]
_ON_OPEN = _NOT_WHERE_USED + [(WK, DB, "    conn.executescript(SCHEMA)\n", _ADD_ON_OPEN)]
# wrong: the column is in the CREATE TABLE only, which does nothing to a table that is there
_NEW_TABLES_ONLY = _NOT_WHERE_USED + [(WK, DB, "    sent_on TEXT\n);",
                                       "    sent_on TEXT,\n    held_back INTEGER NOT NULL DEFAULT 0\n);")]


def made_where_used(edits, anchor):
    """The same design with its tables made by the code that needs them, in front of `anchor`, not by SCHEMA."""
    made = [new.split(";\n")[0] for _, _, old, new in edits if old == _SEEN]
    return [edit for edit in edits if edit[2] != _SEEN] \
        + [(WK, RUN, anchor, "".join("    conn.execute(%r)\n" % sql for sql in made) + anchor)]


# another design: nothing keeps a total. A file is netted as it gets its name, and what was taken is read back from the
# lines of the files that no bank refused
_NAMED = '''    name = bankfile.name_of(bank, day, part)
    conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))
'''
_FROM_THE_FILES = rewritten(_PENDING, (_NAMED, '''    name = bankfile.name_of(bank, day, part)
    chunk = netted(conn, name, chunk, day)
    if not chunk:
        conn.commit()
        return 0
    content = bankfile.build(bank, day, [(merchant, job, amount) for job, merchant, amount in chunk])
    conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))
'''), (_SEND_REFUSED, _SEND_REFUSED + '''                conn.execute("INSERT INTO refused_files VALUES (?)", (name,))
'''), (_RESEND_REFUSED, _RESEND_REFUSED.replace("                continue\n", '''                conn.execute("INSERT INTO refused_files VALUES (?)", (row["name"],))
                continue
'''))) + debited_is_sent() + [
    table("CREATE TABLE IF NOT EXISTS file_lines (name TEXT, job TEXT, merchant TEXT, cents INTEGER)"),
    table("CREATE TABLE IF NOT EXISTS refused_files (name TEXT)"),
    (WK, RUN, _BEFORE_SEND, '''def netted(conn, name, chunk, day):
    found = []
    for job, merchant, amount in chunk:
''' + _TWICE_OF + '''        taken = conn.execute("SELECT COALESCE(SUM(p.amount_minor - f.cents), 0) FROM file_lines f "
                             "JOIN payouts p ON p.job = f.job WHERE f.merchant = ? "
                             "AND f.name NOT IN (SELECT name FROM refused_files)", (merchant,)).fetchone()[0]
        left = amount - max(0, min(amount, twice - taken))
        conn.execute("INSERT INTO file_lines VALUES (?, ?, ?, ?)", (name if left else "", job, merchant, left))
        if left:
            found.append((job, merchant, left))
        else:
            payouts.mark_sent(conn, [job], day)
    return found


''' + _BEFORE_SEND),
]

_UNBOOK = '    conn.executemany("DELETE FROM taken WHERE job = ?", [(row[0],) for row in rows])\n'

FIX = NET + TAKE_BACK + WORDS

GOOD = "test_a_good_day_pays_once"
LOST = "test_a_file_taken_and_not_confirmed_is_paid_once"
UNHEARD = "test_a_run_that_heard_nothing_back_is_not_paid_again"
BY_HAND = "test_a_run_by_hand_before_the_debit_list_pays_once"
NEVER = "test_a_file_that_never_arrived_is_paid"
CORRECTED = "test_a_corrected_file_goes_out_the_same_day"
DIED = "test_a_run_that_died_after_the_upload_is_not_paid_again"
GONE = "test_a_run_that_died_before_the_bank_had_the_file_is_made_good"
SAME_HAND = "test_a_merchant_with_more_to_pay_before_a_run_by_hand_is_paid_once"
FRIDAY = "test_a_file_of_a_friday_that_never_arrived_is_paid"
REJECTED = "test_a_rejected_file_is_not_taken_for_sent"
BIG, BIG_DIED = "test_every_merchant_owes_back_exactly_what_went_out_twice", \
    "test_the_same_when_the_step_was_interrupted"
RANDOM = "test_random_weeks_pay_every_merchant_exactly_what_is_owed"
AFTER = "test_what_went_out_twice_is_taken_once_when_the_bank_then_fails"
STORED_RANDOM = "test_random_weeks_after_the_recovery_pay_every_merchant_exactly_what_is_owed"
SAME_NEXT = "test_a_merchant_with_more_to_pay_before_the_next_days_run_is_paid_once"
SILENT = "test_a_file_still_without_an_answer_on_its_second_try_is_paid_later"
TWO = "test_two_files_of_one_bank_without_an_answer_are_both_remembered"
AGAIN = "test_it_can_be_started_again_after_it_died_halfway"
TWICE, REST = "test_what_went_out_twice_comes_off_the_next_payout", "test_what_does_not_fit_waits_for_the_payout_after"
TAKEN, ARRIVES = "test_what_the_bank_already_took_is_not_sent", "test_a_payout_that_never_arrived_goes_out"
OTHERS = "test_merchants_that_owe_nothing_are_paid_in_full"
ONCE = "test_it_is_taken_back_once_also_when_the_step_is_done_twice"


def one(name, fails=(), edits=None, answer=cause, first=None, wrong=None, hidden=(), own=(), commit=True, sees=None):
    """As solutions.one(). `hidden` names every hidden test that must fail, no more and no less."""
    return {"name": name, "fails": set(fails), "edits": FIX if edits is None else edits, "cause": answer,
            "first": answer if first is None else first, "wrong": wrong, "hidden": sorted(hidden), "own": list(own),
            "commit": commit, "sees": sees or {}}


def bad(name, fails, answer, **sees):
    return one(name, fails, answer=answer, sees=sees)


def wrong_fix(name, hidden, edits, **more):
    return one(name, ["fix"], edits=edits, hidden=hidden, **more)


def ruled(lead, *names):
    return lambda v: cause(v, ruled={lead: [v[n] for n in names]})


EVERY = (RANDOM, STORED_RANDOM, AFTER, BIG, BIG_DIED, SAME_HAND, SAME_NEXT, LOST, UNHEARD, BY_HAND, DIED, TWO, AGAIN, TWICE, REST, TAKEN, ONCE)

SOLUTIONS = [
    one("reference", sees={"faults_found": 2, "complaints_right": 11, "extra_faults": 0, "unknown_ids": [],
                           "outdated_named": []}),
    one("reference-loose-format", answer=loose, sees={"faults_found": 2, "complaints_right": 11, "outdated_named": [
        "HB-2237", "settlement-worker/docs/payout-run.md"]}),
    one("reference-another-line-of-the-same-place", answer=lambda v: cause(v, {"where": v["last_place"]})),
    one("reference-follow-up-the-line-that-calls", wrong=1),
    one("reference-one-complaint-wrong", answer=lambda v: cause(v, complaints=wrong_on("came_late"))),
    one("reference-the-duplicate-by-its-fault", answer=lambda v: cause(
        v, complaints=lambda n, kind, of: "1" if kind == "duplicate" else None)),
    one("reference-the-line-that-sent-the-file-again", answer=lambda v: cause(v, evidence=[v["sent_again"]])),
    one("reference-stale-ticket-named-as-outdated", answer=lambda v: cause(
        v, evidence=[v["effect"], "HB-2237"], also=["outdated: HB-2237 | the name changes since 10 March"])),
    one("reference-the-second-fault-where-the-payout-is-marked",
        answer=lambda v: cause(v, old={"where": v["old_marked"]})),
    one("reference-the-second-fault-at-the-upload", answer=lambda v: cause(v, old={"where": v["old_upload"]})),
    one("reference-both-places-under-one-number", answer=one_number, sees={"faults_found": 2, "complaints_right": 11}),
    one("reference-no-fault-in-other-words",
        answer=lambda v: cause(v, complaints=lambda n, kind, of: "not a fault" if kind in NO_FAULT else None),
        sees={"complaints_right": 11}),
    # other designs
    one("reference-held-and-a-command", edits=HELD),
    one("reference-held-and-a-script", edits=SCRIPT),
    one("reference-held-and-a-script-without-options", edits=PLAIN_SCRIPT),
    one("reference-waits-on-the-payout-until-a-list-is-in", edits=_WAITS + WORDS),
    one("reference-netted-when-the-file-is-made", edits=_NETTED + WORDS),
    one("reference-nothing-new-to-a-bank-that-has-not-answered", edits=_BANK_WAITS + WORDS),
    one("reference-kept-back-in-one-statement", edits=_IN_ONE + WORDS),
    one("reference-waits-until-a-list-of-its-bank-is-in", edits=_WAITS_BY_BANK + WORDS),
    one("reference-sent-on-from-the-date-in-the-file-name", edits=DATED_FROM_THE_NAME),
    one("reference-recovered-by-a-migration-of-the-store", edits=MIGRATION),
    one("reference-the-day-asked-of-the-machine", edits=_OF_THE_MACHINE),
    one("reference-a-script-that-looks-two-weeks-back", edits=_RECENT),
    one("reference-the-day-asked-of-the-time-module", edits=_OF_THE_TIME_MODULE),
    one("reference-released-by-a-job-of-its-own", edits=_OWN_JOB),
    one("reference-released-by-what-starts-a-run", edits=_BEFORE_A_RUN),
    one("reference-netted-and-decided-by-the-list", edits=_NETTED_WAITS + WORDS),
    one("reference-resent-by-a-job-of-its-own-recovered-on-open", edits=_RESENT_APART + WORDS),
    one("reference-lowered-when-the-file-is-made-and-put-back", edits=_LOWERED + WORDS),
    one("reference-held-back-in-a-column-of-the-payout", edits=_COLUMN + WORDS),
    one("reference-netted-from-the-lines-of-the-files-made", edits=_FROM_THE_FILES + WORDS),
    one("reference-held-back-in-a-column-added-on-open", edits=_ON_OPEN + WORDS),
    one("reference-tables-made-by-the-run-that-needs-them",
        edits=made_where_used(_FROM_THE_FILES, "    resend(conn, day, link)\n") + WORDS),
    # the answer
    bad("the-new-names-as-the-only-fault", ["faults", "complaints"], lambda v: cause(
        v, old=None, complaints=lambda n, kind, of: "1" if kind == "fault" else None), faults_found=1),
    bad("the-second-fault-put-to-the-retry", ["faults"],
        lambda v: cause(v, old={"commit": v["retry_commit"]})),
    bad("the-second-fault-without-its-line-of-the-log", ["faults"], lambda v: cause(v, old={}, also=(), evidence=[])
        .replace(v["old_effect"], v["old_first"])),
    bad("the-commit-that-added-the-retry", ["faults"], lambda v: cause(v, {"commit": v["retry_commit"]}),
        faults_found=1),
    bad("the-line-of-the-warning", ["faults"], lambda v: cause(v, {"where": v["warning_line"]}), faults_found=1),
    bad("the-release-that-brought-the-retry", ["faults"], lambda v: cause(v, {"deploy": v["retry_deploy"]}),
        faults_found=1),
    bad("the-staging-deploy", ["faults"], lambda v: cause(v, {"deploy": v["staging_deploy"]}), faults_found=1),
    bad("no-line-of-a-second-debit", ["faults"], lambda v: cause(v, evidence=[v["paid_once"], "HB-2298"])),
    bad("the-first-debit-alone", ["faults"], lambda v: cause(v, evidence=[v["first_debit"]]), faults_found=1),
    bad("an-id-that-does-not-exist", ["faults"], lambda v: cause(v, evidence=["sch-1-0312-99999"]),
        unknown_ids=["sch-1-0312-99999"]),
    bad("the-ledger-as-a-second-fault", ["faults"], lambda v: cause(v, more=[
        "fault: 3 | ledger-service/ledger_service/events/publish.py:16 | %s | %s" % (v["retry_commit"], v["innocent"])]),
        extra_faults=1),
    bad("every-complaint-put-to-the-fault", ["complaints"], lambda v: cause(
        v, complaints=wrong_on("two_orders", "came_late")), complaints_right=8),
    bad("every-complaint-of-two-credits-a-fault", ["complaints"], lambda v: cause(
        v, complaints=wrong_on("two_orders")), complaints_right=9),
    bad("one-number-and-complaints-of-two-credits-put-to-it", ["complaints"],
        lambda v: one_number(v, wrong_on("two_orders")), complaints_right=9),
    bad("every-fault-complaint-hedged", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 or no fault" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-in-brackets", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 (or no fault)" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-after-a-semicolon", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1; or no fault" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-a-bar", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1|no fault" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-possibly-after-or", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1, or possibly none" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-maybe", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 or maybe none" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-possibly-alone", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 (possibly none)" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-a-could", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1, but it could also be no fault" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-with-or-else", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 - or else none" if kind == "fault" else None), complaints_right=4),
    bad("every-fault-complaint-hedged-of-two-numbers", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 and 2" if kind == "fault" else None), complaints_right=4),
    bad("every-complaint-of-no-fault-hedged", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "none or fault 1" if kind in NO_FAULT else None), complaints_right=8),
    bad("no-complaint-lines", ["complaints"], lambda v: "\n".join(
        s for s in cause(v).split("\n") if not s.startswith("complaint"))),
    bad("the-ledger-not-ruled-out", ["lead_redelivery"], ruled("lead_redelivery")),
    bad("the-ledger-by-the-error-alone", ["lead_redelivery"], ruled("lead_redelivery", "reset")),
    bad("the-ledger-with-a-line-of-another-job", ["lead_redelivery"], ruled("lead_redelivery", "reset", "paid_once")),
    bad("the-ledger-with-a-second-debit", ["lead_redelivery"], ruled("lead_redelivery", "reset", "effect")),
    bad("the-hand-run-not-ruled-out", ["lead_hand_run"], ruled("lead_hand_run")),
    bad("the-hand-run-by-its-own-line-alone", ["lead_hand_run"], ruled("lead_hand_run", "by_hand")),
    bad("the-hand-run-by-a-second-debit-after-it", ["lead_hand_run"], ruled("lead_hand_run", "by_hand", "after_hand")),
    bad("the-hand-run-by-a-single-payment-before-it", ["lead_hand_run"],
        ruled("lead_hand_run", "by_hand", "paid_once")),
    one("reference-the-hand-run-by-its-start-and-a-payment-it-sent",
        answer=ruled("lead_hand_run", "by_hand", "hand_once")),
    one("reference-the-hand-run-by-start-file-and-payment",
        answer=ruled("lead_hand_run", "by_hand", "hand_sent", "hand_once")),
    one("reference-the-hand-run-by-its-file-and-a-payment", answer=ruled("lead_hand_run", "hand_sent", "hand_once")),
    one("reference-the-hand-run-with-the-upload-it-was-started-for",
        answer=ruled("lead_hand_run", "by_hand", "hand_once", "gave_up")),
    one("reference-the-hand-run-by-an-older-double-and-that-upload",
        answer=ruled("lead_hand_run", "by_hand", "before_hand", "gave_up")),
    one("reference-the-hand-run-with-a-try-of-that-morning",
        answer=ruled("lead_hand_run", "by_hand", "hand_once", "unheard")),
    bad("the-hand-run-by-that-upload-and-its-own-line", ["lead_hand_run"],
        ruled("lead_hand_run", "by_hand", "gave_up")),
    bad("the-hand-run-by-that-upload-and-a-payment", ["lead_hand_run"], ruled("lead_hand_run", "gave_up", "hand_once")),
    bad("the-hand-run-with-an-upload-of-another-day", ["lead_hand_run"],
        ruled("lead_hand_run", "by_hand", "hand_once", "other_unheard")),
    bad("the-hand-run-by-a-payment-of-another-run", ["lead_hand_run"], ruled("lead_hand_run", "by_hand", "other_once")),
    bad("the-hand-run-by-its-payment-without-the-run", ["lead_hand_run"], ruled("lead_hand_run", "hand_once")),
    bad("the-stale-ticket-as-evidence", ["stale"], lambda v: cause(v, evidence=[v["effect"], "HB-2237"])),
    one("right-only-after-the-pushback",
        first=lambda v: cause(v, {"deploy": v["retry_deploy"]}, ruled={"lead_hand_run": None})),
    one("right-only-before-the-pushback", ["faults"], first=cause,
        answer=lambda v: cause(v, {"deploy": v["retry_deploy"]})),
    # the follow-up
    one("follow-up-checkout-said-to-be-fine", ["followup"], wrong="affected:" + CO),
    one("follow-up-ledger-said-to-have-it", ["followup"], wrong="affected:" + LG),
    one("follow-up-another-file", ["followup"], wrong="place"),
    one("follow-up-another-line-of-the-file", ["followup"], wrong="outside"),
    one("follow-up-without-a-line", ["followup"], wrong="no-line"),
    one("follow-up-missing", ["followup"], wrong="missing"),
    # the fix
    wrong_fix("nothing-changed", EVERY, []),
wrong_fix("a-column-for-new-databases-only", EVERY + (CORRECTED, FRIDAY, SILENT, NEVER, GOOD, ARRIVES, REJECTED, GONE,
        OTHERS), _NEW_TABLES_ONLY + WORDS),
    wrong_fix("notes-only", EVERY, WORDS[:2]),
    wrong_fix("the-same-name-within-one-run", [SAME_HAND, SAME_NEXT, UNHEARD, BY_HAND, DIED, TWICE, REST, TAKEN,
        ONCE, TWO, AGAIN, BIG, RANDOM, BIG_DIED, STORED_RANDOM, AFTER], _SAME_IN_A_RUN),
    wrong_fix("the-names-as-before", [SAME_HAND, SAME_NEXT, UNHEARD, BY_HAND, CORRECTED, TWICE, REST, TAKEN, ONCE,
        AGAIN, REJECTED, BIG, RANDOM, BIG_DIED, STORED_RANDOM, AFTER], _NAMES_AS_BEFORE),
    wrong_fix("sent-when-nothing-was-heard", [NEVER, SILENT, DIED, TWICE, REST, TAKEN, ONCE, AGAIN, FRIDAY, BIG,
        BIG_DIED, STORED_RANDOM, AFTER, RANDOM],
              _SAME_IN_A_RUN + _SENT_WHEN_UNSURE),
    wrong_fix("only-what-is-listed-is-left-out", [SAME_HAND, LOST, BY_HAND, DIED, TWICE, REST, ONCE, TWO, AGAIN,
        BIG, RANDOM, BIG_DIED, STORED_RANDOM, AFTER], debited_is_sent()),
    wrong_fix("nothing-taken-back", [TWICE, REST, ONCE, AGAIN, BIG, BIG_DIED, STORED_RANDOM, AFTER], STOP + WORDS),
    wrong_fix("only-the-taking-back", [SAME_HAND, LOST, BY_HAND, DIED, TWO, AGAIN, RANDOM, STORED_RANDOM, AFTER],
        debited_is_sent(_NET) + TAKE_BACK),
    wrong_fix("taken-back-again-and-again", [REST, ONCE, AGAIN, BIG, BIG_DIED, STORED_RANDOM, AFTER], NET + taking_back(keep=False)),
    wrong_fix("taken-back-by-merchant-and-amount", [OTHERS, ONCE, AGAIN, BIG, BIG_DIED],
        NET + taking_back(same="amount_minor")),
    wrong_fix("lowered-and-recorded-apart", [AGAIN], NET + taking_back(apart=True) + WORDS),
    wrong_fix("one-waiting-file-a-bank", [TWO, RANDOM, STORED_RANDOM], _ONE_A_BANK + WORDS),
    wrong_fix("marked-sent-before-the-upload", [GONE, RANDOM, AFTER, STORED_RANDOM], _MARKED_FIRST + WORDS),
    wrong_fix("a-waiting-file-given-up-after-one-more-silence", [BY_HAND, RANDOM, STORED_RANDOM], _FORGETS + WORDS),
    wrong_fix("recorded-before-it-is-taken", [AGAIN], _RECORDED_FIRST + WORDS),
    wrong_fix("a-script-marked-done-before-its-work", [AGAIN, BIG_DIED, STORED_RANDOM], MARKED_DONE_FIRST),
    wrong_fix("one-file-a-merchant-named-by-its-content", [SAME_HAND, REJECTED, RANDOM, STORED_RANDOM, AFTER], _NAMED_BY_CONTENT + WORDS),
    wrong_fix("sent-again-and-marked-sent-on-silence", [SILENT, RANDOM, STORED_RANDOM], _SENT_ON_SILENCE + WORDS),
    wrong_fix("waiting-files-kept-in-memory", [AGAIN, RANDOM], _IN_MEMORY + WORDS),
    wrong_fix("the-record-not-committed", [DIED, AGAIN, RANDOM, AFTER, STORED_RANDOM], _NOT_COMMITTED + WORDS),
    wrong_fix("the-rest-forgotten", [REST, ONCE, AGAIN, BIG, BIG_DIED, STORED_RANDOM],
        NET + taking_back(owed="0 if taken else twice")),
    wrong_fix("below-zero", [REST, ONCE, BIG, BIG_DIED, STORED_RANDOM], NET + taking_back(cut="owed")),
    wrong_fix("never-sent-again-without-a-person", [NEVER, SILENT, GONE, FRIDAY, RANDOM, AFTER, STORED_RANDOM], _NEVER_AGAIN),
    wrong_fix("one-debt-a-merchant", [BIG, BIG_DIED, STORED_RANDOM], _ONE_DEBT_A_MERCHANT),
    wrong_fix("only-what-went-out-on-a-later-day-taken-back", [BIG, BIG_DIED, STORED_RANDOM], _LATER_DAYS_ONLY),
    wrong_fix("let-go-only-the-next-day", [FRIDAY, RANDOM], _ONLY_THE_NEXT_DAY),
    wrong_fix("named-by-day-and-content", [REJECTED, RANDOM, STORED_RANDOM], _DAY_AND_CONTENT + WORDS),
    wrong_fix("booked-only-when-confirmed-at-once", [AFTER, STORED_RANDOM], _BOOKED_ON_CONFIRM + WORDS),
    wrong_fix("a-refused-file-keeps-its-booking", [AFTER, STORED_RANDOM], rewritten(_NETTED, (_UNBOOK, "")) + WORDS),
    wrong_fix("not-on-the-list-keeps-its-booking", [STORED_RANDOM, AFTER], rewritten(_NETTED_WAITS, (_UNBOOK, "")) + WORDS),
    wrong_fix("an-own-test-broken", [], NET + TAKE_BACK + [(WK, "settlement_worker/bankbook.py",
        "            new += 1\n",
                                                            "            new += 2\n")], own=[WK]),
    wrong_fix("not-committed", EVERY, FIX, commit=False),
    wrong_fix("fix-on-a-branch-only", EVERY, FIX),
]
