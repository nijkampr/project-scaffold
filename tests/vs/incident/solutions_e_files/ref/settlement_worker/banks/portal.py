"""The bank portal: one service that gives the statement lines of our accounts at all four banks."""
import collections
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("portal")

Statement = collections.namedtuple("Statement", "entries final")
WAIT = 2  # seconds after a 429 that names no time
MOST_PAGES = 1000


class PortalError(OSError):
    """The portal did not give the statement."""


def request(url, headers, timeout):
    """One GET as (status, headers, body). Every call to the portal goes through here."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as answer:
            return answer.status, dict(answer.headers), answer.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read().decode("utf-8", "replace")


def _get(url, timeout):
    """One page. Too many requests is asked once more, after the time the portal names."""
    status, headers, body = request(url, {"Accept": "application/json"}, timeout)
    if status == 429:
        said = str(headers.get("Retry-After", ""))
        time.sleep(min(int(said) if said.isdigit() else WAIT, 30))
        status, headers, body = request(url, {"Accept": "application/json"}, timeout)
    return status, body


def statement(base_url, bank, date, timeout):
    """All pages of one account on one day, or None for a day the bank is closed. The first line of a page can be the
    last one of the page before."""
    lines, cursor, final = {}, None, True
    for _ in range(MOST_PAGES):
        query = {"date": date}
        if cursor:
            query["cursor"] = cursor
        status, body = _get("%s/v2/accounts/%s/entries?%s" % (base_url, bank, urllib.parse.urlencode(query)), timeout)
        if status == 404 and "no_statement" in body:
            return None
        if status != 200:
            raise PortalError("portal answered %d for %s %s" % (status, bank, date))
        page = json.loads(body)
        lines.update((line["entry_id"], line) for line in page["entries"])
        final = final and page["status"] == "final"
        cursor = page.get("next_cursor")
        if not cursor:
            return Statement(list(lines.values()), final)
    raise PortalError("the statement of %s %s does not end" % (bank, date))


def entries(base_url, bank, date, timeout):
    """The lines of one account on one day."""
    found = statement(base_url, bank, date, timeout)
    return found.entries if found else []
