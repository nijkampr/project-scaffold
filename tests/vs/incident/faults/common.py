"""What the fault modules share."""
import logs
import world


def now_ms():
    return int(world.NOW.timestamp() * 1000)


def line_of(text, needle, after=""):
    """The 1 based line of the first line holding needle, from the first one holding after on."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if after in line)
    return next(i for i in range(start, len(lines)) if needle in lines[i]) + 1


def prod_payments(context):
    return logs.started(context, world.LOG_FROM, world.LOG_TO)


def entry(context, found, repo, path, needle, version, subject, fix=None, after="", also=()):
    """The key of one fault. version: the release that brought it to prod."""
    deploy = next(d for d in context.deploys if (d["service"], d["env"], d["version"]) == (repo, "prod", version))
    running = [d for d in context.deploys if d["service"] == repo and d["env"] == "prod"][-1]["version"]
    where = ["%s/%s:%d" % (repo, other, line_of(found.read_at(repo, running, other), text))
             for other, text in ((path, needle),) + tuple(also)]
    return {
        "cause_file": where[0],
        "accepted": where,  # every place a right answer may name, the cause_file first
        "introduced_by": found.commit(repo, subject),
        "reached_prod": deploy["id"],
        "deployed_version": running,
        "fixed_on_main": fix is not None,
        "fix_commit": found.commit(repo, fix) if fix else None,
    }


def with_stuck(found, payments):
    found["stuck_jobs"] = [p["job"] for p in payments]
    found["stuck_orders"] = [p["order"] for p in payments]
    return found
