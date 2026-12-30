"""The log files: payments walking through the three services, plus the ordinary noise of the hosts.

Every message is one that the code of the repos writes. What happens to a booking event is not scripted: the event
builder of the deployed ledger and the parser of the deployed worker are run on it.

Which scheduled run takes a deferred booking and which request the gateway refuses follow from the schedule and the
config files of the deployed release. Prod writes no debug lines.

A day is written from its own random streams, so days can be made in batches: days 1 to 14 at once give the same
files as 1 to 7 followed by 8 to 14.
"""
import builtins
import datetime as dt
import json
import os
import types

import world
from rng import Stream

HOSTS = {
    "prod": {"checkout-api": ("co-1", "co-2"), "settlement-worker": ("wk-1", "wk-2"), "ledger-service": ("lg-1", "lg-2"),
             "gateway": ("gw-1",), "scheduler": ("sch-1",)},
    "staging": {"checkout-api": ("co-s1",), "settlement-worker": ("wk-s1",), "ledger-service": ("lg-s1",),
                "gateway": ("gw-s1",), "scheduler": ("sch-s1",)},
}
PAYMENTS_A_DAY = {"prod": (870, 650), "staging": (40, 8)}  # weekday, weekend
BACKGROUND = {"prod": 1.0, "staging": 0.08}
SETTLE_LOOKBACK = 6    # days a payment can still write lines after the day it started
SWEEP_LOOKBACK = 14    # days the sweeper looks back

CO, WK, LG = world.SERVICES
GW, SC = "gateway", "scheduler"
REPO_OF = {GW: CO, SC: WK}  # the streams that have no repo of their own
SCHEDULE_FROM = "2026-02-01"  # the scheduler's log goes back further than the others
RUN_LOOKAHEAD = 14  # days a deferred booking is looked at for a run that takes it
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
BODY_ORDER, BODY_CALLBACK = (300, 40), (900, 430)  # bytes of a request: fixed part, and per item of the basket
DAY = 86400000
# The shops that sell through the company.
SHOPS = tuple("%s %s" % (first, second)
              for first in ("Maple", "Harbor", "Copper", "Juniper", "Willow", "Amber", "Cedar", "Linden")
              for second in ("Garden", "Books", "Cycles", "Pantry", "Studio", "Outdoor"))
CARRIERS = ("snelvoet", "bezorgbij", "pakjesmaat", "kustpost")
PACKAGES = ("ledger_service", "settlement_worker")


def slug(shop):
    return shop.lower().replace(" ", "-")


def day_start(day):
    """Milliseconds since 1970 at the start of a date."""
    return (day - dt.date(1970, 1, 1)).days * DAY


class Context:
    def __init__(self, seed, incidents, deploys):
        self.seed, self.incidents, self.deploys = seed, incidents, deploys
        self.settings = world.settings_history(incidents)
        self.rates = {"timeout_slow": 0.05, "timeout": 0.004, "lock": 0.45, "split": 0.055, "big_basket": 0.015}
        for incident in incidents:
            self.rates.update(getattr(incident, "RATES", {}))
        self._code, self._payments, self._running = {}, {}, {}

    def setting(self, service, env, key, default, ms):
        moment = dt.datetime.fromtimestamp(ms / 1000, world.UTC)
        return world.setting(self.settings, service, env, key, default, moment)

    def running(self, service, env, ms):
        """The deploy in effect, or the first one for a moment before any."""
        key = (service, env)
        if key not in self._running:
            self._running[key] = [(int(world.when(d["at"][:16]).timestamp() * 1000), d) for d in self.deploys
                                  if d["service"] == service and d["env"] == env]
        found = self._running[key][0][1]
        for at, deploy in self._running[key]:
            if at <= ms:
                found = deploy
        return found

    def modules(self, files):
        """The files of a release, as (path, source), run as modules that can import each other. {name: module}."""
        if files not in self._code:
            found = {}

            def imports(name, scope=None, local=None, fromlist=(), level=0):
                if name.split(".")[0] in PACKAGES:
                    return types.SimpleNamespace(**found)
                return builtins.__import__(name, scope, local, fromlist, level)

            for path, source in files:
                if not path.endswith(".py"):
                    continue
                space = {"__builtins__": dict(vars(builtins), __import__=imports), "__file__": path}
                exec(compile(source, path, "exec"), space)  # code of the generated repos, which we wrote
                found[os.path.basename(path)[:-3]] = types.SimpleNamespace(**space)
            self._code[files] = found
        return self._code[files]

    def booking(self, env, shape, ms):
        """What the deployed worker does with the deployed ledger's event: 'ok', 'fill' or 'park'."""
        builders = self.modules(self.running(LG, env, ms)["watched"])["builders"]
        parser = self.modules(self.running(WK, env, ms)["watched"])["parse"]
        entry = {"entry_id": "en-0", "job": "J-0", "provider_ref": "t-0",
                 "lines": [("cash", 100), ("merchant:1", -90), ("fee:platform", -10)]}
        raw = json.dumps(getattr(builders, "booked_" + shape)(entry))
        try:
            parser.parse(raw, True)
            return "ok"
        except parser.Unreadable:
            return "park" if self.setting(WK, env, "events.strict_parsing", False, ms) else "fill"

    def files_setting(self, service, env, key, default, ms):
        """A value as the running release has it: its config files, then what is set on the host."""
        found = dict(self.running(service, env, ms)["watched"])
        value = default
        for path in ("config/base.json", "config/env/%s.json" % env):
            value = json.loads(found.get(path) or "{}").get(key, value)
        return self.setting(service, env, key, value, ms)

    def runs(self, env, day):
        """(moment, name, entry) of the scheduled jobs of a day, from the schedule of the release running then."""
        found = []
        start = day_start(day)
        for hour in range(24):
            at = start + hour * 3600000 + 5000
            schedule = json.loads(dict(self.running(WK, env, at)["watched"]).get("config/schedule.json") or "{}")
            for name, entry in sorted(schedule.items()):
                if entry["hour_utc"] == hour and (entry["days"] == "daily" or WEEKDAYS[day.weekday()] in
                                                  entry["days"].split(",")):
                    found.append((at, name, entry))
        return found

    def settling_run(self, env, booked):
        """The first run of settle-deferred that takes a booking made at that moment, or None."""
        first = dt.date(1970, 1, 1) + dt.timedelta(days=booked // DAY)
        for ahead in range(RUN_LOOKAHEAD):
            for at, name, entry in self.runs(env, first + dt.timedelta(days=ahead)):
                if name == "settle-deferred" and at > booked >= at - entry["lookback_hours"] * 3600000:
                    return at
        return None

    # -- payments ---------------------------------------------------------------------------------

    def payments(self, env, day):
        """The payments that start on a day, each with every line it will write."""
        key = (env, day)
        if key not in self._payments:
            stream = Stream(self.seed, "payments", env, day.isoformat())
            count = PAYMENTS_A_DAY[env][1 if day.weekday() >= 5 else 0]
            count = count * stream.between(92, 108) // 100
            starts = sorted(stream.between(0, DAY - 1) for _ in range(count))
            self._payments[key] = [self._payment(env, stream, day_start(day) + at) for at in starts]
            for incident in self.incidents:
                if hasattr(incident, "hold"):  # what the incident delays
                    for payment in self._payments[key]:
                        incident.hold(env, payment)
                if hasattr(incident, "waited_for"):  # the same, for one that looks at what was deployed
                    for payment in self._payments[key]:
                        incident.waited_for(self, env, payment)
        return self._payments[key]

    def _payment(self, env, stream, start):
        hosts = HOSTS[env]
        co, wk, lg, gw, sch = (stream.pick(hosts[s]) for s in (CO, WK, LG, GW, SC))
        items = stream.between(37, 70) if stream.chance(self.rates["big_basket"]) else stream.between(1, 12)
        p = {"order": "ord_" + stream.hex(8), "payment": "pay_" + stream.hex(12), "job": "J-" + stream.hex(8),
             "entry": "en-" + stream.hex(10), "start": start, "lines": [], "authorised": None, "closed": None,
             "parked": None, "deferred": None, "run": None, "lost": None, "split": False, "shop": stream.pick(SHOPS),
             "amount": items * stream.between(320, 2400), "items": items, "method": None, "gave_up": False, "cancelled": False}
        lines, job, payment = p["lines"], p["job"], p["payment"]
        at = [start]

        def step(low, high):
            at[0] += stream.between(low, high)
            return at[0]

        def say(service, host, level, component, message, ms=None):
            lines.append((at[0] if ms is None else ms, service, host, level, component, message))

        def request(path, status, size, ms=None):
            say(GW, gw, "INFO", "access", "POST %s %d bytes=%d ms=%d req=r-%s"
                % (path, status, size, stream.between(2, 40), stream.hex(8)), ms)

        method = stream.pick(["card"] * 31 + ["instant"] * 12 + ["transfer"] * 4 + ["wallet"] * 3)
        p["method"] = method
        split = p["split"] = stream.chance(self.rates["split"]) and method in ("card", "instant")
        request("/v1/orders", 201, BODY_ORDER[0] + BODY_ORDER[1] * items + stream.between(0, 25))
        say(CO, co, "INFO", "api", "POST /v1/orders 201 %dms" % stream.between(18, 140))
        step(1, 20)
        say(CO, co, "INFO", "orders", "order received order=%s payment=%s job=%s shop=%s amount=%d items=%d method=%s"
            % (p["order"], payment, job, slug(p["shop"]), p["amount"], items, method))
        limit = self.setting(CO, env, "provider.timeout_seconds", 10, start)
        rate = self.rates["timeout_slow" if limit <= 5 else "timeout"]
        attempt = 1
        while True:
            step(5, 40)
            say(CO, co, "DEBUG", "provider", "request sent payment=%s job=%s attempt=%d" % (payment, job, attempt))
            # a slow spell: one time-out makes the next one likelier
            if not stream.chance(rate if attempt == 1 else min(0.3, rate * 5)):
                break
            step(limit * 1000, limit * 1000 + 30)
            say(CO, co, "ERROR", "provider", "request timed out after %dms payment=%s job=%s attempt=%d"
                % (limit * 1000, payment, job, attempt))
            attempt += 1
            if attempt > 3:
                say(CO, co, "ERROR", "provider", "no answer from the provider payment=%s job=%s" % (payment, job))
                step(1, 10)
                say(CO, co, "INFO", "orders", "order status=failed job=%s" % job)
                p["closed"], p["gave_up"] = at[0], True
                return p
        step(180, 2600)
        outcome = "declined" if stream.chance(0.03) else "succeeded"
        if stream.chance(0.02):  # the shopper leaves the provider's page, nothing is charged
            outcome = "cancelled"
            step(20000, 600000)
        say(CO, co, "INFO", "provider", "response status=%s payment=%s job=%s" % (outcome, payment, job))
        step(200, 4000)
        body = BODY_CALLBACK[0] + BODY_CALLBACK[1] * items + stream.between(0, 200)

        def callback(outcome):
            """The provider's call. False: the gateway refused it, and the two further tries too."""
            if body > self.files_setting(CO, env, "gateway.max_body_bytes", 262144, at[0]):
                for wait in (0, 60000, 600000):
                    request("/v1/webhooks/provider", 413, body, at[0] + wait + stream.between(0, 900))
                return False
            request("/v1/webhooks/provider", 200, body)
            say(CO, co, "INFO", "api", "POST /v1/webhooks/provider 200 %dms" % stream.between(4, 30))
            say(CO, co, "INFO", "webhooks", "webhook accepted outcome=%s job=%s" % (outcome, job))
            return True

        if not callback(outcome):
            if outcome == "succeeded":
                p["lost"] = at[0]
            else:
                p["closed"] = at[0]
            return p
        if outcome != "succeeded":
            say(CO, co, "INFO", "orders", "order status=%s job=%s" % ("failed" if outcome == "declined" else outcome, job))
            p["closed"], p["cancelled"] = at[0], outcome == "cancelled"
            return p
        say(CO, co, "INFO", "orders", "order status=pending job=%s" % job)
        p["authorised"] = at[0]
        if method == "transfer":  # the funds arrive days later, sometimes not at all
            days, never, extra = stream.between(1, 3), stream.chance(0.04), stream.between(0, DAY - 1)
            if never:
                return p
            at[0] += days * DAY + extra
            if not callback("funded"):
                p["lost"] = at[0]
                return p
            say(CO, co, "INFO", "orders", "order status=pending job=%s" % job)
        step(20, 200)
        say(CO, co, "INFO", "publish", "published type=payment.authorized job=%s" % job)

        def locked():
            minute = at[0] % DAY // 60000
            if 120 <= minute < 145 and stream.chance(self.rates["lock"]):
                say(WK, wk, "ERROR", "reconcile", "database is locked job=%s attempt=1 of=3" % job)
                step(1500, 6000)

        def intake(kind, event):
            say(WK, wk, "DEBUG", "consumer", "intake type=%s event=%s" % (kind, event))
            locked()

        step(30, 900)
        authorised = "pa-" + job[2:]
        intake("payment.authorized", authorised)
        if stream.chance(0.008):
            say(WK, wk, "DEBUG", "consumer", "event set aside event=%s queue=duplicates code=E_DUP" % authorised,
                at[0] + 800)
        step(2, 30)
        say(WK, wk, "INFO", "consumer", "settlement opened job=%s" % job)
        step(2, 50)
        say(WK, wk, "INFO", "settle", "booking requested job=%s" % job)
        step(20, 700)
        say(LG, lg, "DEBUG", "intake", "booking request read job=%s" % job)
        step(3, 60)
        say(LG, lg, "INFO", "book", "booked job=%s entry=%s lines=%d" % (job, p["entry"], 3 if split else 2))
        step(2, 40)
        shape = "split" if split else "single"
        say(LG, lg, "INFO", "publish", "published type=entry.booked job=%s" % job)
        step(20, 900)
        booked = "ev-" + p["entry"]
        intake("entry.booked", booked)
        result = self.booking(env, shape, at[0])
        step(1, 25)
        if result == "park":
            say(WK, wk, "DEBUG", "consumer", "event set aside event=%s queue=dead_letter code=E_SCHEMA" % booked)
            p["parked"] = at[0]
            return p
        if result == "fill":
            say(WK, wk, "DEBUG", "parse", "filled from job record event=%s keys=1" % booked)
        on, out = WK, wk  # where the settlement is completed
        if method in self.setting(WK, env, "settle.deferred_methods", [], at[0]):
            say(WK, wk, "DEBUG", "deferred", "settlement deferred job=%s" % job)
            p["deferred"] = at[0]
            p["run"] = self.settling_run(env, at[0])
            if p["run"] is None:
                return p
            at[0] = p["run"] + stream.between(5, 2000)
            on, out = SC, sch
            say(on, out, "INFO", "deferred", "settlement complete job=%s entry=%s" % (job, p["entry"]))
        else:
            say(on, out, "INFO", "settle", "settlement complete job=%s entry=%s" % (job, p["entry"]))
        step(2, 40)
        say(on, out, "INFO", "publish", "published type=settlement.completed job=%s" % job)
        if stream.chance(0.3):
            say(on, out, "DEBUG", "payout", "payout line built merchant=%s reference=%s"
                % (slug(p["shop"]), job[2:].rjust(16, "0")))
        step(30, 700)
        say(CO, co, "DEBUG", "intake", "intake type=settlement.completed event=settlement-%s" % job)
        say(CO, co, "INFO", "orders", "order status=paid job=%s" % job)
        p["closed"] = at[0]
        if stream.chance(0.3):
            self._shipment(env, stream, say, co, job, at[0] + stream.between(3600000, 2 * DAY))
        if stream.chance(0.012):
            step(3600000, 2 * DAY)
            say(LG, lg, "INFO", "book", "booked job=%s entry=%s-r lines=%d" % (job, p["entry"], 3 if split else 2))
            say(LG, lg, "INFO", "reverse", "reversal booked job=%s entry=%s-r" % (job, p["entry"]))
            say(LG, lg, "INFO", "publish", "published type=entry.reversed job=%s" % job)
            step(50, 900)
            intake("entry.reversed", "rv-%s-r" % p["entry"])
            say(WK, wk, "INFO", "refund", "settlement reversed job=%s reason=shopper_request" % job)
            say(WK, wk, "INFO", "publish", "published type=refund.completed job=%s" % job)
            step(30, 700)
            say(CO, co, "DEBUG", "intake", "intake type=refund.completed event=refund-%s" % job)
            say(CO, co, "INFO", "orders", "order status=refunded job=%s" % job)
        return p

    def _shipment(self, env, stream, say, co, job, ms):
        """A carrier says where a parcel is. Some leave out their own name."""
        event = "sh-" + stream.hex(10)
        carrier = stream.pick(CARRIERS)
        unnamed = stream.chance(0.03)
        say(CO, co, "DEBUG", "intake", "intake type=shipment.updated event=%s" % event, ms)
        if unnamed and self.setting(CO, env, "events.strict_parsing", False, ms):
            say(CO, co, "DEBUG", "intake", "event set aside event=%s queue=dead_letter code=E_SCHEMA" % event, ms + 3)
        else:
            say(CO, co, "INFO", "orders", "shipment noted job=%s carrier=%s" % (job, None if unnamed else carrier), ms + 3)

    # -- the rest of a day ------------------------------------------------------------------------

    def background(self, env, day):
        stream = Stream(self.seed, "background", env, day.isoformat())
        start, hosts = day_start(day), HOSTS[env]
        lines = []

        def some(per_day, service, level, component, message):
            for _ in range(int(per_day * BACKGROUND[env] * stream.between(80, 120) / 100 + 0.5)):
                lines.append((start + stream.between(0, DAY - 1), service, stream.pick(hosts[service]), level,
                              component, message()))

        for host in hosts[CO]:
            for tick in range(0, DAY, 300000):
                lines.append((start + tick + stream.between(0, 900), CO, host, "INFO", "api",
                              "GET /healthz 200 %dms" % stream.between(0, 3)))
        some(380, CO, "INFO", "api", lambda: "GET /v1/orders/ord_%s 200 %dms" % (stream.hex(8), stream.between(3, 60)))
        some(70, CO, "INFO", "api", lambda: "GET /v1/orders/ord_%s 404 %dms" % (stream.hex(8), stream.between(2, 9)))
        some(90, CO, "INFO", "quote", lambda: "order refused market=%s problems=%d"
             % (stream.pick(("nl", "be", "de", "fr", "es", "it")), stream.between(1, 2)))
        some(14, CO, "WARNING", "webhooks", lambda: "bad signature job=None")
        for _ in range(int(150 * BACKGROUND[env] * stream.between(80, 120) / 100 + 0.5)):
            at, host, event = start + stream.between(0, DAY - 1001), stream.pick(hosts[WK]), "pn-" + stream.hex(10)
            lines.append((at, WK, host, "DEBUG", "consumer", "intake type=partner.notice event=%s" % event))
            lines.append((at + stream.between(2, 900), WK, host, "INFO", "consumer", "partner notice topic=%s"
                          % stream.pick(("fees", "maintenance", "statement-ready", "rates"))))
        some(4, WK, "DEBUG", "consumer", lambda: "event set aside event=pn-%s queue=dead_letter code=E_TYPE"
             % stream.hex(10))
        some(2, LG, "ERROR", "intake", lambda: "booking request lacks currency job=None, stopping")
        some(55, LG, "WARNING", "posting", lambda: "booking outside the limits group=%s problems=%d"
             % (stream.pick(("cash", "merchant", "fee", "clearing", "fx")), stream.between(1, 3)))
        some(18, LG, "WARNING", "publish", lambda: "publish failed job=J-%s attempt=1 error=[Errno 104] "
             "Connection reset by peer" % stream.hex(8))
        for host in hosts[WK]:
            checked = stream.between(300, 420) if env == "prod" else stream.between(8, 30)
            first = start + 2 * 3600000 + stream.between(0, 4000)
            lines.append((first, WK, host, "INFO", "reconcile", "reconcile started"))
            lines.append((first + stream.between(1100000, 1500000), WK, host, "INFO", "reconcile",
                          "reconcile finished checked=%d gaps=0" % checked))
        for deploy in self.deploys:
            if deploy["env"] == env and deploy["at"][:10] == day.isoformat():
                at = int(world.when(deploy["at"][:16]).timestamp() * 1000)
                for host in hosts[deploy["service"]]:
                    lines.append((at + stream.between(2000, 40000), deploy["service"], host, "INFO", "boot",
                                  "starting version=%s" % deploy["version"]))
        return lines

    def sweeps(self, env, day):
        start, lines = day_start(day), []
        window = [p for back in range(SWEEP_LOOKBACK, -1, -1)
                  for p in self.payments(env, day - dt.timedelta(days=back))]
        host = HOSTS[env][CO][0]
        for hour in (1, 7, 13, 19):
            now = start + hour * 3600000 + 5000
            waiting = [p for p in window if p["authorised"] is not None and p["authorised"] < now - 3600000
                       and (p["closed"] is None or p["closed"] > now)]
            for index, p in enumerate(waiting):
                lines.append((now + index, CO, host, "WARNING", "sweeper", "order awaiting completion order=%s age=%ds"
                              % (p["order"], (now - p["start"]) // 1000)))
            lines.append((now + len(waiting), CO, host, "INFO", "sweeper", "sweep finished waiting=%d" % len(waiting)))
        return lines

    def scheduled(self, env, day):
        """What the scheduler writes about its jobs. A run of settle-deferred counts what it took."""
        stream = Stream(self.seed, "scheduler", env, day.isoformat())
        host, lines = HOSTS[env][SC][0], []
        for at, name, _ in self.runs(env, day):
            if name == "settle-deferred":
                items = sum(1 for back in range(SETTLE_LOOKBACK, -1, -1)
                            for p in self.payments(env, day - dt.timedelta(days=back)) if p["run"] == at)
            else:
                items = stream.between(0, 40 if env == "prod" else 4)
                for incident in self.incidents:
                    if hasattr(incident, "items"):  # a job the incident counts itself
                        known = incident.items(self, env, day, name)
                        items = items if known is None else known
            took = stream.between(200000, 900000) if name == "reconcile" else stream.between(2100, 90000)
            lines.append((at - 1000, SC, host, "INFO", "scheduler", "job started name=%s" % name))
            done = at + took
            for incident in self.incidents:
                if hasattr(incident, "ended"):  # a job with lines of its own says that it is done after the last one
                    done = max(done, (incident.ended(self, env, day, name) or 0) + 40)
            lines.append((done, SC, host, "INFO", "scheduler", "job finished name=%s items=%d" % (name, items)))
        return lines

    def written(self, env, line):
        """False for a debug line in an environment that logs from INFO up."""
        ms, service, _, level = line[:4]
        return level != "DEBUG" or self.setting(REPO_OF.get(service, service), env, "log.level", "DEBUG", ms) == "DEBUG"

    def day_lines(self, env, day):
        first = day_start(day)
        lines = [line for back in range(SETTLE_LOOKBACK, -1, -1)
                 for p in self.payments(env, day - dt.timedelta(days=back))
                 for line in p["lines"] if first <= line[0] < first + DAY]
        lines += self.background(env, day)
        lines += self.sweeps(env, day)
        lines += self.scheduled(env, day)
        for incident in self.incidents:
            if hasattr(incident, "log_lines"):
                lines += incident.log_lines(self, env, day)
        lines = [line for line in lines if self.written(env, line)]
        lines.sort()
        return lines


def _write_day(data, env, day, files, lines, clip):
    start, date = day_start(day), day.isoformat()
    for ms, service, host, level, component, message in lines:
        if clip is not None and ms > clip:
            continue
        offset = ms - start
        out = files[(service, host)]
        out.append("%sT%02d:%02d:%02d.%03dZ %s %-7s lid=%s-%s%s-%05d %s: %s\n" % (
            date, offset // 3600000, offset // 60000 % 60, offset // 1000 % 60, offset % 1000, host, level,
            host, date[5:7], date[8:], len(out) + 1, component, message))
    for (service, host), out in files.items():
        folder = os.path.join(data, "logs", env, service, host)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, date + ".log"), "w", encoding="utf-8", newline="") as handle:
            handle.write("".join(out))


def write_days(context, data, first, last, until=None):
    """Writes data/logs/<env>/<service>/<host>/<date>.log for each date from first to last, both included.

    until: a datetime; nothing later is written. A day written again with a later until keeps its earlier lines.
    """
    day, end = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    clip = None if until is None else int(until.timestamp() * 1000)
    while day <= end:
        for env in HOSTS:
            files = {(s, h): [] for s, hosts in HOSTS[env].items() for h in hosts}
            _write_day(data, env, day, files, context.day_lines(env, day), clip)
        day += dt.timedelta(days=1)


def write_schedule_history(context, data, before):
    """The scheduler's log of the days from SCHEDULE_FROM up to the day before before."""
    day = dt.date.fromisoformat(SCHEDULE_FROM)
    while day < dt.date.fromisoformat(before):
        for env in HOSTS:
            files = {(SC, h): [] for h in HOSTS[env][SC]}
            _write_day(data, env, day, files, sorted(context.scheduled(env, day)), None)
        day += dt.timedelta(days=1)


def parked(context, first, last, until=None):
    """The prod payments whose booking event was set aside, oldest first."""
    day, end = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    clip = None if until is None else int(until.timestamp() * 1000)
    found = []
    while day <= end:
        found += [p for p in context.payments("prod", day)
                  if p["parked"] is not None and (clip is None or p["parked"] <= clip)]
        day += dt.timedelta(days=1)
    return sorted(found, key=lambda p: p["parked"])


def started(context, first, last):
    """The prod payments that start from date first to date last, oldest first."""
    day, end = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    while day <= end:
        yield from context.payments("prod", day)
        day += dt.timedelta(days=1)
