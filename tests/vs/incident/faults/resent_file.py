"""Two faults make merchants get paid twice, through one worker that sends the bank files itself.

resent_file: an upload the bank does not confirm in time is tried again. That did no harm within a run while the file
kept its name, as a bank refuses a name it has had. A later commit gave every upload a name of its own, so that a
corrected file could go out the same day. Since that release the retry of a file the bank had taken pays it again.

forgotten_file: from its first version the run keeps nothing of a file it got no answer about, and counts its payouts as
not sent. The file of a later day has the day in its name, so the next run pays them again. Each payout that went out
twice is of one of the two: the same day, or a later one.

What the banks do on a morning is fixed below (TROUBLE); every other upload is confirmed at once."""
import datetime as dt
import zlib

import logs
import world
from faults import common
from rng import Stream

NAME = "resent_file"
RATES = {}
SETTINGS = []

W, C, L = "settlement-worker", "checkout-api", "ledger-service"
_PAYOUTS, _RUN, _LINK = "settlement_worker/payouts.py", "settlement_worker/payoutrun.py", "settlement_worker/banklink.py"
_BOOK, _FILE = "settlement_worker/bankbook.py", "settlement_worker/bankfile.py"
_SETTLE, _DEFERRED = "settlement_worker/settle.py", "settlement_worker/deferred.py"
_CLI, _JOBS = "settlement_worker/cli.py", "settlement_worker/scheduler/jobs.py"
_SUBJECT = "bankfile: a corrected file can go out the same day"
_SENDS = "payout run: the worker sends the bank files itself"

BANKS = ("noordbank", "kadebank", "polderbank", "leiebank")  # in the order of bankfile.BANKS
CODES = {"noordbank": "NB", "kadebank": "KB", "polderbank": "PB", "leiebank": "LB"}
CAUSE_RELEASE = "2.4.0"
FIRST_RELEASE = "2.2.0"  # the first with a payout run

# (day, bank) to what happens to the first file of the morning, one entry per attempt: "lost" (the bank took it, no
# confirmation came), "down" (it never arrived) and "ok" (confirmed). Three tries in a morning.
TROUBLE = {
    ("2026-03-06", "noordbank"): ("lost", "ok"),
    ("2026-03-09", "kadebank"): ("down", "ok"),
    ("2026-03-09", "leiebank"): ("lost", "ok"),
    ("2026-03-11", "noordbank"): ("lost", "ok"),
    ("2026-03-12", "kadebank"): ("down", "ok"),
    ("2026-03-13", "polderbank"): ("lost", "ok"),
    ("2026-03-16", "leiebank"): ("lost", "down", "down"),
    ("2026-03-17", "kadebank"): ("down", "down", "down"),
    ("2026-03-18", "noordbank"): ("lost", "ok"),
    ("2026-03-19", "polderbank"): ("down", "ok"),
    ("2026-03-20", "noordbank"): ("lost", "down", "down"),
}
HAND_RUN = "2026-03-17T09:30"  # a person ran the payout run again, HB-2279


def bank_of(merchant):
    return BANKS[zlib.crc32(merchant.encode()) % len(BANKS)]


_PAYOUTS_PY = '''"""What goes to the merchant for each settled job, and whether it was sent."""
import logging
import zlib

from settlement_worker import db, fees

log = logging.getLogger("payouts")

BANKS = ("noordbank", "kadebank", "polderbank", "leiebank")


def bank_of(merchant):
    """The bank that pays a merchant."""
    return BANKS[zlib.crc32(merchant.encode()) % len(BANKS)]


def record(conn, job):
    """Store what is owed for a job that is settled. A second call changes nothing."""
    row = db.job_row(conn, job)
    amount = row["amount_minor"] - fees.capped(row["method"], row["amount_minor"])
    conn.execute("INSERT OR IGNORE INTO payouts (job, merchant, bank, amount_minor) VALUES (?, ?, ?, ?)",
                 (job, row["merchant"], bank_of(row["merchant"]), amount))


def due(conn, bank):
    """(job, merchant, amount) of what a bank has to pay and was not sent yet."""
    return [tuple(r) for r in conn.execute(
        "SELECT p.job, p.merchant, p.amount_minor FROM payouts p JOIN jobs j ON j.job = p.job "
        "WHERE p.bank = ? AND p.sent_on IS NULL AND j.status = 'settled' ORDER BY p.merchant, p.job", (bank,))]


def mark_sent(conn, jobs, day):
    conn.executemany("UPDATE payouts SET sent_on = ? WHERE job = ? AND sent_on IS NULL", [(day, job) for job in jobs])
'''

_BOOK_PY = '''"""What the banks say they debited. A bank gives the list of a day in the afternoon."""
import logging

log = logging.getLogger("bankbook")


def load(conn, rows):
    """rows: (bank, file, job, merchant, amount_minor) of each debit. A second load changes nothing."""
    new = 0
    for bank, file, job, merchant, amount in rows:
        cursor = conn.execute("INSERT OR IGNORE INTO bank_debits VALUES (?, ?, ?, ?, ?)",
                              (bank, file, job, merchant, amount))
        if cursor.rowcount:
            log.info("debit listed bank=%s file=%s job=%s merchant=%s amount=%d", bank, file, job, merchant, amount)
            new += 1
    return new


def of_merchant(conn, merchant):
    """(file, job, amount) of every debit for a merchant."""
    return [tuple(r) for r in conn.execute(
        "SELECT file, job, amount_minor FROM bank_debits WHERE merchant = ? ORDER BY file, job", (merchant,))]
'''

_LINK_PY = '''"""The link to the banks: a folder per bank that the file transfer picks up.

A link has two calls, and every bank behaves the same on them:

    put(bank, name, content)  hand a file to the bank. TimeoutError: no confirmation came in time, the bank may or may
                              not have the file. Refused("DUPLICATE"): the bank has had a file of this name.
                              Refused("FORMAT"): the bank does not accept the content, and it keeps the name.
    debits(day)               (bank, file, job, merchant, amount_minor) of what the banks debited on a day
"""
import glob
import os


class Refused(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Folder:
    def __init__(self, root):
        self.root = root

    def put(self, bank, name, content):
        folder = os.path.join(self.root, bank)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name)
        if os.path.exists(path):
            raise Refused("DUPLICATE")
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)

    def debits(self, day):
        """The debits of a day, from the list the transfer puts in the folder of each bank: file,job,merchant,amount."""
        found = []
        for path in sorted(glob.glob(os.path.join(self.root, "*", "debits-%s.csv" % day))):
            bank = os.path.basename(os.path.dirname(path))
            with open(path, encoding="utf-8") as handle:
                for line in handle.read().splitlines():
                    name, job, merchant, amount = line.split(",")
                    found.append((bank, name, job, merchant, int(amount)))
        return found


def connect(settings):
    return Folder(settings["bank.drop"])
'''

_RUN_PY = '''"""The morning payout run: the due payouts of each bank, in files of the batch size."""
import datetime as dt
import logging

from settlement_worker import bankbook, bankfile, banklink, config, payouts

log = logging.getLogger("payouts")


def run(conn, now, link, settings, by="schedule"):
    """Returns how many payouts were sent."""
    day = now.date().isoformat()
    log.info("payout run started day=%s by=%s", day, by)
    total = 0
    for bank in bankfile.BANKS:
        rows = payouts.due(conn, bank)
        for part, chunk in enumerate(bankfile.batches(rows, settings["payout.batch_size"]), 1):
            total += send(conn, bank, day, part, chunk, link)
    log.info("payout run finished day=%s payouts=%d", day, total)
    return total


def send(conn, bank, day, part, chunk, link):
    """One file."""
    content = bankfile.build(bank, day, [(merchant, job, amount) for job, merchant, amount in chunk])
    name = bankfile.name_of(bank, day, part)
    try:
        link.put(bank, name, content)
    except (TimeoutError, banklink.Refused) as exc:
        log.warning("upload failed bank=%s part=%d error=%s", bank, part, exc)
        return 0
    payouts.mark_sent(conn, [job for job, _, _ in chunk], day)
    log.info("bank file sent bank=%s file=%s payouts=%d", bank, name, len(chunk))
    return len(chunk)


def scheduled(conn):
    """The run of the schedule, on the link of this host."""
    settings = config.load()
    sent = run(conn, dt.datetime.now(dt.timezone.utc), banklink.connect(settings), settings)
    conn.commit()
    return sent


def import_debits(conn, day):
    """The lists of the banks of a day."""
    loaded = bankbook.load(conn, banklink.connect(config.load()).debits(day))
    conn.commit()
    return loaded
'''

_NAME_PY = '''

def name_of(bank, day, part):
    """The name a bank knows a file by: its code, the day and the number of the file."""
    return "%s-%s-%02d" % (CODES[bank], day.replace("-", ""), part)
'''
_CODES = 'BANKS = {"noordbank": noordbank, "kadebank": kadebank, "polderbank": polderbank, "leiebank": leiebank}\n'

KEY_LINE = '    return "%s-%s-%02d-%s" % (CODES[bank], day.replace("-", ""), part, uuid.uuid4().hex[:6])\n'
_NAME_BEFORE = '''    """The name a bank knows a file by: its code, the day and the number of the file."""
    return "%s-%s-%02d" % (CODES[bank], day.replace("-", ""), part)
'''
_NAME_AFTER = '''    """The name a bank knows a file by: its code, the day, the number of the file and a mark of this upload."""
''' + KEY_LINE

_ONE_TRY = '''    name = bankfile.name_of(bank, day, part)
    try:
        link.put(bank, name, content)
    except (TimeoutError, banklink.Refused) as exc:
        log.warning("upload failed bank=%s part=%d error=%s", bank, part, exc)
        return 0
    payouts.mark_sent(conn, [job for job, _, _ in chunk], day)
    log.info("bank file sent bank=%s file=%s payouts=%d", bank, name, len(chunk))
    return len(chunk)
'''
_TRIES = '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
        try:
            link.put(bank, name, content)
        except TimeoutError:
            log.warning("upload not confirmed bank=%s part=%d attempt=%d", bank, part, attempt)
            continue
        except banklink.Refused as exc:
            if exc.code != "DUPLICATE":
                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                return 0
            log.info("bank has the file already bank=%s file=%s", bank, name)
        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)
        log.info("bank file sent bank=%s file=%s payouts=%d attempt=%d", bank, name, len(chunk), attempt)
        return len(chunk)
    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))
    return 0
'''

_PAYOUT_MD = '''# Payout run

When a job is settled the worker stores what the merchant gets in the table `payouts`: the amount less the fee.

- The run is on working days at 06:00 UTC. Each bank gets files of `payout.batch_size` payouts.
- `worker payout-run` runs it by hand. It sends what is not marked as sent.
- A payout is marked as sent when the bank confirmed its file.
- A file is named after the bank, the day and its number.
- At 16:00 the job `import-debits` loads what the banks say they debited that day into the table `bank_debits`.
'''
_RETRY_MD = '''- An upload that the bank does not confirm in time is tried again. A bank refuses a name it has had, so an upload can
  be tried again without paying twice.
'''

_TEST = '''import datetime as dt
import unittest

from settlement_worker import bankbook, config, db, deferred, holds, payoutrun, payouts, settle

NOW = dt.datetime(2026, 3, 2, 6, tzinfo=dt.timezone.utc)


class Link:
    def __init__(self, *fails):
        self.fails, self.files = list(fails), []

    def put(self, bank, name, content):
        if self.fails:
            raise self.fails.pop(0)
        self.files.append((bank, name, content))


def store(*merchants):
    conn = db.connect()
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    for n, merchant in enumerate(merchants):
        job = "J-0000000%d" % n
        db.open_job(conn, job, 1000, "EUR", merchant, "instant")
        settle.complete(conn, job, "en-%d" % n)
    return conn


class PayoutRunTest(unittest.TestCase):
    def test_a_settled_job_is_paid_once(self):
        conn, link = store("harbor-books"), Link()
        settings = config.load({})
        self.assertEqual(payoutrun.run(conn, NOW, link, settings), 1)
        self.assertEqual(payoutrun.run(conn, NOW, link, settings), 0)
        self.assertEqual(len(link.files), 1)
        self.assertEqual(payouts.due(conn, payouts.bank_of("harbor-books")), [])

    def test_an_upload_that_failed_stays_due(self):
        conn = store("harbor-books")
        bank = payouts.bank_of("harbor-books")
        self.assertEqual(payoutrun.run(conn, NOW, Link(*[TimeoutError()] * 9), config.load({})), 0)
        self.assertEqual(len(payouts.due(conn, bank)), 1)

    def test_the_debits_of_a_bank_are_kept_once(self):
        conn = db.connect()
        row = ("kadebank", "KB-1", "J-1", "harbor-books", 100)
        self.assertEqual((bankbook.load(conn, [row]), bankbook.load(conn, [row])), (1, 0))


if __name__ == "__main__":
    unittest.main()
'''
_TEST_END = '''    def test_the_debits_of_a_bank_are_kept_once(self):'''
_TEST_RETRY = '''    def test_an_upload_that_is_not_confirmed_is_tried_again(self):
        conn, link = store("harbor-books"), Link(TimeoutError())
        self.assertEqual(payoutrun.run(conn, NOW, link, config.load({})), 1)
        self.assertEqual(len(link.files), 1)

''' + _TEST_END
_TEST_NAME = '''    def test_every_upload_gets_a_name_of_its_own(self):
        names = {bankfile.name_of("kadebank", "2026-03-02", 1) for _ in range(3)}
        self.assertEqual(len(names), 3)

''' + _TEST_END

_SUB = '    sub.add_parser("dead-letters", help="set aside events per code")\n'
_BRANCH = '        return 0 if row else 1\n'

COMMITS = [
    (W, "2026-02-09T11:15", "Ilse Verhoeven", "payouts: store what a merchant gets for a settlement", [
        (_PAYOUTS, "", _PAYOUTS_PY),
        ("settlement_worker/db.py", "CREATE TABLE IF NOT EXISTS seen (", '''CREATE TABLE IF NOT EXISTS payouts (
    job TEXT PRIMARY KEY,
    merchant TEXT NOT NULL,
    bank TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    sent_on TEXT
);
CREATE TABLE IF NOT EXISTS bank_debits (
    bank TEXT NOT NULL,
    file TEXT NOT NULL,
    job TEXT NOT NULL,
    merchant TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    PRIMARY KEY (file, job)
);
CREATE TABLE IF NOT EXISTS seen ('''),
        (_SETTLE, "from settlement_worker import db, deferred\n", "from settlement_worker import db, deferred, payouts\n"),
        (_SETTLE, '    db.set_status(conn, job, "settled", entry_id)\n',
         '    db.set_status(conn, job, "settled", entry_id)\n    payouts.record(conn, job)\n'),
        (_DEFERRED, "from settlement_worker import db\n", "from settlement_worker import db, payouts\n"),
        (_DEFERRED, '        db.set_status(conn, row["job"], "settled", row["entry_id"])\n',
         '        db.set_status(conn, row["job"], "settled", row["entry_id"])\n'
         '        payouts.record(conn, row["job"])\n'),
    ]),
    (W, "2026-02-12T14:40", "Ilse Verhoeven", _SENDS, [
        (_BOOK, "", _BOOK_PY),
        (_LINK, "", _LINK_PY),
        (_RUN, "", _RUN_PY),
        (_FILE, _CODES, _CODES + 'CODES = {"noordbank": "NB", "kadebank": "KB", "polderbank": "PB", "leiebank": "LB"}\n'
         + _NAME_PY),
        ("docs/payout-run.md", "", _PAYOUT_MD),
        ("tests/test_payout_run.py", "", _TEST),
        ("config/base.json", '  "log.level"', '  "bank.drop": "spool",\n  "log.level"'),
        ("config/schedule.json", '  "cleanup"',
         '  "payout-run": {"days": "mon,tue,wed,thu,fri", "hour_utc": 6, "lookback_hours": 72},\n'
         '  "import-debits": {"days": "mon,tue,wed,thu,fri", "hour_utc": 16, "lookback_hours": 0},\n  "cleanup"'),
        (_JOBS, "    return jobs\n",
         '    from settlement_worker import payoutrun\n'
         '    jobs["payout-run"] = lambda since: payoutrun.scheduled(conn)\n'
         '    jobs["import-debits"] = lambda since: payoutrun.import_debits(conn, since.date().isoformat())\n'
         '    return jobs\n'),
        (_CLI, "import argparse\nimport sys\n\nfrom settlement_worker import db\n",
         "import argparse\nimport datetime as dt\nimport sys\n\n"
         "from settlement_worker import banklink, config, db, payoutrun\n"),
        (_CLI, _SUB, _SUB + '    sub.add_parser("payout-run", help="send the payouts that are due")\n'),
        (_CLI, _BRANCH, _BRANCH + '''    if args.command == "payout-run":
        settings = config.load()
        sent = payoutrun.run(conn, dt.datetime.now(dt.timezone.utc), banklink.connect(settings), settings, by="hand")
        conn.commit()
        out.write("%d\\n" % sent)
        return 0
'''),
    ]),
    (W, "2026-02-18T10:05", "Tomas Brandsma", "payout run: try an upload again when no confirmation comes", [
        (_RUN, 'log = logging.getLogger("payouts")\n', 'log = logging.getLogger("payouts")\nATTEMPTS = 3\n'),
        (_RUN, _ONE_TRY, _TRIES),
        ("docs/payout-run.md", "- A file is named after the bank, the day and its number.\n",
         "- A file is named after the bank, the day and its number.\n" + _RETRY_MD),
        ("tests/test_payout_run.py", _TEST_END, _TEST_RETRY),
    ]),
    (W, "2026-03-04T15:10", "Sander Kuipers", _SUBJECT, [
        (_FILE, "import logging\n", "import logging\nimport uuid\n"),
        (_FILE, _NAME_BEFORE, _NAME_AFTER),
        ("tests/test_payout_run.py", "from settlement_worker import bankbook, config,",
         "from settlement_worker import bankbook, bankfile, config,"),
        ("tests/test_payout_run.py", _TEST_END, _TEST_NAME),
    ]),
]


# -- what happened -----------------------------------------------------------------------------------

def _minute(text):
    return int(world.when(text).timestamp() * 1000)


def _days(first, last):
    day, end = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    while day <= end:
        yield day
        day += dt.timedelta(days=1)


def settled(context, env):
    """Every settlement of the days of the logs and the week before them: {ms, job, merchant, amount, payment}."""
    cache = context.__dict__.setdefault("settled", {})
    if env not in cache:
        rows = []
        first = dt.date.fromisoformat(world.LOG_FROM) - dt.timedelta(days=logs.SETTLE_LOOKBACK)
        for day in _days(first.isoformat(), world.LOG_TO):
            for p in context.payments(env, day):
                for ms, _, _, _, _, message in p["lines"]:
                    if message.startswith("settlement complete "):
                        merchant = logs.slug(p["shop"])
                        rows.append({"ms": ms, "job": p["job"], "merchant": merchant, "payment": p,
                                     "amount": p["amount"] - _fee(p["method"], p["amount"])})
        cache[env] = sorted(rows, key=lambda row: (row["ms"], row["job"]))
    return cache[env]


def _fee(method, amount):
    fixed, basis_points = {"card": (10, 140), "instant": (29, 0), "transfer": (25, 0), "wallet": (10, 160)}[method]
    return min(amount, fixed + amount * basis_points // 10000)


def happened(context, env):
    """The payout runs from the first day of the logs to now, as the deployed code does them, and the debit lists the
    banks gave. {lines, files, debits, sent}: files are those a bank took, debits the listed ones with their moment."""
    cache = context.__dict__.setdefault("happened", {})
    if env in cache:
        return cache[env]
    stream = Stream(context.seed, "payout-run", env)
    host = logs.HOSTS[env]["scheduler"][0]
    lines, files, debits, counts, ends = [], [], [], {}, {}

    def say(ms, level, component, message):
        lines.append((ms, "scheduler", host, level, component, message))

    now = common.now_ms()
    before = _minute("2026-03-05T06:00")  # what settled up to the run before the logs was sent then
    waiting = [row for row in settled(context, env) if row["ms"] > before]
    moments = []
    for day in _days(world.LOG_FROM, world.LOG_TO):
        for at, name, _ in context.runs(env, day):
            if name == "payout-run":
                moments.append((at, "schedule"))
        if env == "prod" and day.isoformat() == HAND_RUN[:10]:
            moments.append((_minute(HAND_RUN), "hand"))
    for at, by in sorted(moments):
        if at > now:
            continue
        day = (dt.date(1970, 1, 1) + dt.timedelta(days=at // logs.DAY)).isoformat()
        new_names = context.running(W, env, at)["version"] >= CAUSE_RELEASE
        size = context.setting(W, env, "payout.batch_size", 200, at)
        say(at + 40, "INFO", "payouts", "payout run started day=%s by=%s" % (day, by))
        ms, total = at + 500, 0
        for bank in BANKS:
            due = sorted((row for row in waiting if row["ms"] <= at and bank_of(row["merchant"]) == bank),
                         key=lambda row: (row["merchant"], row["job"]))
            for part in range(1, (len(due) + size - 1) // size + 1):
                chunk = due[(part - 1) * size:part * size]
                answers = TROUBLE.get((day, bank), ("ok",)) if env == "prod" and part == 1 and by == "schedule" \
                    else ("ok",)
                had, done = set(), False
                for attempt, answer in enumerate(answers, 1):
                    name = "%s-%s-%02d" % (CODES[bank], day.replace("-", ""), part)
                    if new_names:
                        name += "-" + stream.hex(6)
                    ms += stream.between(400, 2500)
                    refused = name in had
                    if not refused and answer in ("lost", "ok"):
                        had.add(name)
                        files.append({"day": day, "bank": bank, "file": name, "rows": chunk, "at": ms,
                                      "by": by, "attempt": attempt})
                    if answer != "ok" and not refused:
                        ms += 30000
                        say(ms, "WARNING", "payouts", "upload not confirmed bank=%s part=%d attempt=%d"
                            % (bank, part, attempt))
                        continue
                    if refused:
                        say(ms, "INFO", "payouts", "bank has the file already bank=%s file=%s" % (bank, name))
                    say(ms + 3, "INFO", "payouts", "bank file sent bank=%s file=%s payouts=%d attempt=%d"
                        % (bank, name, len(chunk), attempt))
                    done = True
                    break
                if done:
                    total += len(chunk)
                    gone = {row["job"] for row in chunk}
                    waiting = [row for row in waiting if row["job"] not in gone]
                else:
                    say(ms + 5, "ERROR", "payouts", "upload gave up bank=%s part=%d payouts=%d" % (bank, part, len(chunk)))
        say(ms + 900, "INFO", "payouts", "payout run finished day=%s payouts=%d" % (day, total))
        counts[(day, by)] = total
        ends[(day, by)] = ms + 900
    for day in _days(world.LOG_FROM, world.LOG_TO):
        for at, name, _ in context.runs(env, day):
            if name != "import-debits":
                continue
            ms, listed = at + 700, 0
            for one in files:
                if one["day"] != day.isoformat():
                    continue
                for row in one["rows"]:
                    ms += 2
                    listed += 1
                    say(ms, "INFO", "bankbook", "debit listed bank=%s file=%s job=%s merchant=%s amount=%d"
                        % (one["bank"], one["file"], row["job"], row["merchant"], row["amount"]))
                    if ms <= now:
                        debits.append({"at": ms, "day": one["day"], "bank": one["bank"], "file": one["file"], "row": row})
            counts[(day.isoformat(), "import-debits")] = listed
            ends[(day.isoformat(), "import-debits")] = ms
    cache[env] = {"lines": lines, "files": files, "debits": debits, "counts": counts, "ends": ends}
    return cache[env]


def doubled(context):
    """{job: its listed debits, oldest first} of every job a bank debited more than once."""
    found = {}
    for one in happened(context, "prod")["debits"]:
        found.setdefault(one["row"]["job"], []).append(one)
    return {job: ones for job, ones in found.items() if len(ones) > 1}


def items(context, env, day, name):
    """What the scheduler says a job of this fault took, or None."""
    if name in ("payout-run", "import-debits") and day.isoformat() < world.LOG_FROM:  # before the other logs
        stream = Stream(context.seed, "payout-items", env, day.isoformat())
        days = 3 if day.weekday() == 0 else 1
        return days * (stream.between(700, 850) if env == "prod" else stream.between(25, 40))
    return happened(context, env)["counts"].get((day.isoformat(), "schedule" if name == "payout-run" else name))


def ended(context, env, day, name):
    """When the last line of a payout job was written, or None for a job that wrote none."""
    return happened(context, env)["ends"].get((day.isoformat(), "schedule" if name == "payout-run" else name))


def _resets(context, env, day):
    """Now and then the queue resets the connection while the ledger publishes a booking: it sends the same event again."""
    first, found = logs.day_start(day), []
    stream = Stream(context.seed, "resets", env, day.isoformat())
    for back in range(logs.SETTLE_LOOKBACK, -1, -1):
        for p in context.payments(env, day - dt.timedelta(days=back)):
            for ms, service, host, level, _, message in p["lines"]:
                if service == L and message.startswith("published type=entry.booked ") and first <= ms < first + logs.DAY \
                        and stream.chance(0.015):
                    found.append((ms - stream.between(1, 2), L, host, "WARNING", "publish",
                                  "publish failed job=%s attempt=1 error=[Errno 104] Connection reset by peer" % p["job"]))
    return found


def log_lines(context, env, day):
    first = logs.day_start(day)
    if not world.LOG_FROM <= day.isoformat() <= world.LOG_TO:
        return []
    lines = [line for line in happened(context, env)["lines"] if first <= line[0] < first + logs.DAY]
    return lines + _resets(context, env, day)


def _one_fault(context, out, same_day):
    ones = doubled(context)
    jobs = [job for job in sorted(ones) if (ones[job][0]["day"] == ones[job][-1]["day"]) == same_day]
    return common.with_stuck(out, [dict(job=job, order=ones[job][0]["row"]["payment"]["order"]) for job in jobs])


def key(context, found):
    """The new names: what went out again on the day of its first file."""
    out = common.entry(context, found, W, _FILE, KEY_LINE.strip(), CAUSE_RELEASE, _SUBJECT, also=(
        (_RUN, "name = bankfile.name_of(bank, day, part)"), (_RUN, "link.put(bank, name, content)")))
    return _one_fault(context, out, True)


def forgotten_key(context, found):
    """No memory of a file without an answer: what went out again on a later day. The day in the name is part of it."""
    out = common.entry(context, found, W, _RUN, "rows = payouts.due(conn, bank)", FIRST_RELEASE, _SENDS, also=(
        (_RUN, "payouts.mark_sent(conn, [job for job, _, _ in chunk], day)"),
        (_RUN, 'log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))'),
        (_RUN, "name = bankfile.name_of(bank, day, part)"), (_RUN, "link.put(bank, name, content)"), (_FILE, KEY_LINE.strip()),
        (_PAYOUTS, "sent_on IS NULL")))
    # the line after the give-up is part of it: it returns that nothing was sent. "return 0" alone is on two lines
    source = found.read_at(W, out["deployed_version"], _RUN).split("\n")
    gave_up = next(n for n, line in enumerate(source, 1) if "upload gave up" in line)
    assert source[gave_up].strip() == "return 0", source[gave_up]
    out["accepted"].append("%s/%s:%d" % (W, _RUN, gave_up + 1))
    return _one_fault(context, out, False)
