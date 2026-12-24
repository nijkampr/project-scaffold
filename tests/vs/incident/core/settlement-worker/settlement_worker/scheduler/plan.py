"""When a job runs. A plan says the days, the hour and how far back the job looks."""
import datetime as dt
import json
import os

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                     "schedule.json")

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


#+ 2025-06-23 scheduler: read the schedule from the config
def load(path=_PATH):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def runs_on(entry, day):
    return entry["days"] == "daily" or DAYS[day.weekday()] in entry["days"].split(",")
#-

#+ 2025-09-22 scheduler: a job looks back a number of hours
def window_start(entry, now):
    return now - dt.timedelta(hours=entry["lookback_hours"])
#-
