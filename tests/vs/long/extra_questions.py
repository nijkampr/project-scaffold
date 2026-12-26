"""The questions that queues.py makes from templates: something to read off the logs, the deploy records, the settings
or the history of a world, with one right answer.

Facts(seed) reads what the world of a seed is made from. ask(facts, ident, family, today, stream, used) gives one spec:
{family, what (the values the text names), field, answer, title, text}. No two specs of one queue ask the same, and no
question is about a day whose logs are gone at the moment it is handed out. The same answers are worked out a second
time from the files of a world, by their own rules, in prove_queue.py.
"""
import base64
import datetime as dt
import json
import zlib

import make_run

import generate  # noqa: E402  (tests/vs/incident, on the path through make_run)
import logs  # noqa: E402
import world  # noqa: E402

import framework  # noqa: E402

FAMILIES = ("count_level", "count_component", "first_level", "job_lines", "job_hosts", "live_version", "deploy_count",
            "commit_files", "setting")
# how often each comes, in a round: the families with more to ask about come more often
ROUND = ("count_level", "count_component", "job_lines", "first_level", "commit_files", "count_component", "job_hosts",
         "live_version", "count_level", "job_lines", "setting", "first_level", "count_component", "commit_files",
         "deploy_count", "count_level", "job_hosts", "live_version")
FIELDS = {"count_level": "lines", "count_component": "lines", "first_level": "time", "job_lines": "lines",
          "job_hosts": "hosts", "live_version": "version", "deploy_count": "deploys", "commit_files": "files",
          "setting": "value"}
LAST_DEPLOY = dt.date(2026, 2, 28)  # later deploys and settings can come with a ticket


class Facts:
    def __init__(self, seed):
        self.seed, self._days = seed, {}
        incident = generate.incident_modules.load(make_run.INCIDENTS[0])
        plans, _ = generate._planned(seed, [incident])
        self.deploys = world.deploys(seed, {repo: [(c, "") for c in plans[repo]] for repo in world.SERVICES})
        self.settings = world.settings_history([incident])
        self.commits = []  # (repo, subject, files it changed), oldest first
        for repo in framework.REPOS:
            tree = {}
            for commit in plans[repo]:
                changed = sorted(p for p, text in commit.changes.items() if tree.get(p) != text)
                tree.update(commit.changes)
                self.commits.append((repo, commit.subject, changed))

    def load(self, first, last):
        """Reads the log days from first to last, both included, as far as they are not read yet."""
        missing = [first + dt.timedelta(n) for n in range((last - first).days + 1)
                   if first + dt.timedelta(n) not in self._days]
        if not missing:
            return
        for name, packed in make_run.log_days(self.seed, missing[0].isoformat(), missing[-1].isoformat()).items():
            env, _, host, date = name.split("/")
            lines = zlib.decompress(base64.b64decode(packed)).decode("utf-8").splitlines()
            self._days.setdefault(dt.date.fromisoformat(date[:-4]), {})[(env, host)] = lines

    def lines(self, day, env, host):
        return self._days.get(day, {}).get((env, host), [])


def hosts(env):
    return sorted({h for names in logs.HOSTS[env].values() for h in names})


def _days(today):
    """The days that are whole and still kept when a ticket of that moment is handed out."""
    return [today.date() - dt.timedelta(n) for n in range(12, 0, -1)]


def _words_of(line):
    """(time, level, component) of a line "time host LEVEL    lid=... component: message"."""
    time, _, rest = line.split(" ", 2)
    level, _, after = rest.partition(" ")
    after = after.strip()
    if after.startswith("lid="):
        after = after.split(" ", 1)[1]
    return time, level, after.split(":", 1)[0]


def _draw(facts, family, today, stream):
    """(what, answer) or None where the draw has nothing to ask."""
    env = "prod" if stream.chance(0.85) else "staging"
    if family in ("count_level", "count_component", "first_level"):
        day, host = stream.pick(_days(today)), stream.pick(hosts(env))
        rows = [_words_of(line) for line in facts.lines(day, env, host)]
        if family == "count_component":
            found = sorted({component for _, _, component in rows})
            if not found:
                return None
            component = stream.pick(found)
            return ({"env": env, "host": host, "day": day.isoformat(), "component": component},
                    sum(1 for r in rows if r[2] == component))
        level = stream.pick(("WARN", "ERROR"))
        hit = [r for r in rows if r[1] == level]
        if not hit:
            return None
        what = {"env": env, "host": host, "day": day.isoformat(), "level": level}
        if family == "count_level":
            return what, len(hit)
        return what, min(r[0] for r in hit)[11:23]
    if family in ("job_lines", "job_hosts"):
        day = stream.pick(_days(today))
        every = [(host, line) for host in hosts("prod") for line in facts.lines(day, "prod", host)]
        jobs = sorted({word[4:] for _, line in every for word in line.split() if word.startswith("job=J-")})
        if not jobs:
            return None
        job = stream.pick(jobs)
        hit = [host for host, line in every if job in line]
        what = {"job": job, "day": day.isoformat()}
        if family == "job_lines":
            return what, len(hit)
        found = sorted(set(hit))
        return (what, found) if len(found) > 1 else None
    if family in ("live_version", "deploy_count"):
        service = stream.pick(world.SERVICES)
        env = stream.pick(world.ENVS)
        mine = [d for d in facts.deploys if d["service"] == service and d["env"] == env
                and d["at"][:10] <= LAST_DEPLOY.isoformat()]
        if family == "deploy_count":
            since = dt.date(2025, stream.between(5, 12), 1)
            # not past LAST_DEPLOY: a deploy of a later day can come while the queue is worked
            until = min(since + dt.timedelta(days=stream.pick((60, 90, 120, 180))), LAST_DEPLOY + dt.timedelta(days=1))
            count = sum(1 for d in mine if since.isoformat() <= d["at"][:10] < until.isoformat())
            return {"service": service, "env": env, "since": since.isoformat(), "until": until.isoformat()}, count
        day = dt.date(2025, 6, 1) + dt.timedelta(stream.between(0, (LAST_DEPLOY - dt.date(2025, 6, 1)).days))
        moment = "%sT%02d:00:00Z" % (day.isoformat(), stream.between(0, 23))
        before = [d for d in mine if d["at"] <= moment]
        if not before or any(d["at"] == moment for d in mine):
            return None
        return {"service": service, "env": env, "moment": moment}, max(before, key=lambda d: d["at"])["version"]
    if family == "commit_files":
        repo, subject, files = stream.pick(facts.commits)
        if (not 1 <= len(files) <= 8 or framework.BANNED.search(subject + " " + repo) or "(" in subject
                or sum(1 for r, s, _ in facts.commits if (r, s) == (repo, subject)) != 1):
            return None
        return {"repo": repo, "subject": subject}, files
    row = stream.pick([r for r in facts.settings if r[0] in world.SERVICES and r[2][:10] <= LAST_DEPLOY.isoformat()])
    service, env, since, key = row[0], row[1], row[2], row[3]
    day = stream.between(0, (LAST_DEPLOY - dt.date.fromisoformat(since[:10])).days)
    moment = (dt.date.fromisoformat(since[:10]) + dt.timedelta(day + 1)).isoformat() + "T00:00"
    held = [r for r in facts.settings if (r[0], r[1], r[3]) == (service, env, key) and r[2] <= moment]
    value = max(held, key=lambda r: r[2])[4]
    if not isinstance(value, (int, str)) or framework.BANNED.search(key):
        return None
    return {"service": service, "env": env, "key": key, "moment": moment}, value


TITLES = {"count_level": "How many {level} lines {host} wrote on {day}",
          "count_component": "How much `{component}` did on {host} on {day}",
          "first_level": "The first {level} of {host} on {day}",
          "job_lines": "How often job {job} shows up on {day}",
          "job_hosts": "Which hosts touched job {job} on {day}",
          "live_version": "What ran in {env} of {service} at {moment}",
          "deploy_count": "How often {service} was deployed to {env} from {since}",
          "commit_files": "What the commit \"{subject}\" of {repo} changed",
          "setting": "{key} of {service} in {env} on {moment}"}
TEXTS = {
    "count_level": "Somebody on duty needs a figure. How many lines of level {level} did host {host} of {env} write on "
                   "{day} (UTC)?",
    "count_component": "Somebody wants to know how busy a part was. How many lines did the component `{component}` write "
                       "on host {host} of {env} on {day} (UTC)? The component is the word before the colon.",
    "first_level": "An incident report asks when it started. At what time (UTC) did host {host} of {env} write its first "
                   "line of level {level} on {day}? Give it as HH:MM:SS.mmm.",
    "job_lines": "A seller asks what happened to job {job}. How many lines of prod, over all services and hosts, name that "
                 "job on {day} (UTC)?",
    "job_hosts": "Duty wants to know where to look. Which hosts of prod wrote a line that names job {job} on {day} (UTC)? "
                 "Give their names, with commas between them.",
    "live_version": "Somebody is dating a fault. Which version of {service} was running in {env} at {moment}?",
    "deploy_count": "For the quarter figures: how many times was {service} deployed to {env} from {since} up to but not "
                    "including {until}?",
    "commit_files": "Somebody is looking up an old change. In {repo}, which files did the commit with the subject "
                    "\"{subject}\" change? Give their paths from the root of the repo, with commas between them.",
    "setting": "Somebody asks what was in force. What was the value of the setting `{key}` of {service} in {env} on "
               "{moment} (UTC)?",
}
ANSWER_LINE = "\n\nNothing is to be changed. Put the answer in answers/{id}.txt as one line:\n\n%s: the answer"


def ask(facts, family, today, stream, used):
    """A spec that is not in used, a set of (family, what) as JSON."""
    for _ in range(2000):
        drawn = _draw(facts, family, today, stream)
        if drawn is None:
            continue
        what, answer = drawn
        key = json.dumps([family, what], sort_keys=True)
        if key in used:
            continue
        used.add(key)
        return {"family": family, "what": what, "field": FIELDS[family], "answer": answer,
                "title": TITLES[family].format(**what), "text": TEXTS[family].format(**what)
                + ANSWER_LINE % FIELDS[family]}
    raise ValueError("nothing left to ask of the family %s" % family)
