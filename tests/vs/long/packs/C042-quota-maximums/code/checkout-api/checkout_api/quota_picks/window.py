"""The week a maximum is for."""
import datetime as dt


def first_day(day):
    """The first day of the week of a delivery day: its Monday."""
    date = dt.date.fromisoformat(day)
    return (date - dt.timedelta(days=date.weekday())).isoformat()
