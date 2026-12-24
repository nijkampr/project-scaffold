"""The replies of the banks to the files of Monday 30 March: Kadebank turns one of its two away for its length."""
import datetime as dt

import logs

DAY = dt.date(2026, 3, 30)


def lines(context, env, day):
    if env != "prod" or day != DAY:
        return []

    def said(hour, minute, second, level, component, message):
        return (logs.day_start(day) + (hour * 3600 + minute * 60 + second) * 1000 + 214, "scheduler", "sch-1", level,
                component, message)

    def reply(hour, minute, second, level, rest):
        return said(hour, minute, second, level, "bankfile", "bank reply " + rest)

    return [
        said(6, 0, 2, "INFO", "bankfile", "bank files written bank=kadebank files=1 payouts=178"),
        said(6, 0, 3, "INFO", "bankfile", "bank files written bank=kadebank files=1 payouts=210"),
        said(6, 0, 4, "INFO", "bankfile", "bank files written bank=polderbank files=1 payouts=94"),
        reply(6, 41, 17, "INFO", "bank=kadebank file=KB-20260330-01 result=accepted lines=180"),
        reply(6, 41, 52, "ERROR", "bank=kadebank file=KB-20260330-02 result=rejected reason=too_many_lines lines=212 "
              "limit=180"),
        reply(7, 2, 9, "ERROR", "bank=polderbank file=PB-20260330-01 result=rejected reason=field_length lines=96"),
    ]
