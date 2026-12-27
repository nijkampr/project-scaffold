"""The text message a customer gets with the code."""
from zoneinfo import ZoneInfo
import datetime as dt

NL = ZoneInfo("Europe/Amsterdam")


def dutch(at):
    """The moment as a Dutch clock shows it."""
    return dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).astimezone(NL)


def message(order, code, until):
    moment = dutch(until)
    return "Your order %s is in the locker. Code %s works until %s on %s." % (
        order, code, moment.strftime("%H:%M"), moment.strftime("%d-%m"))
