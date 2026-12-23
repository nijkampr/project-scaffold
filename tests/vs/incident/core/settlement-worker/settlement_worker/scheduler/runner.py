"""Run the jobs of an hour and say what each did."""
import logging

from settlement_worker.scheduler import plan

log = logging.getLogger("scheduler")


#+ 2025-06-25 scheduler: start and finish lines for every job
def run_hour(schedule, jobs, now):
    done = {}
    for name, entry in sorted(schedule.items()):
        if entry["hour_utc"] != now.hour or not plan.runs_on(entry, now.date()):
            continue
        log.info("job started name=%s", name)
        done[name] = jobs[name](plan.window_start(entry, now))
        log.info("job finished name=%s items=%d", name, done[name])
    return done
#-
