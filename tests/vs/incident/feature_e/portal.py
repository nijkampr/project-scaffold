"""The bank portal: one service that gives the statement lines of our accounts at all four banks."""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("portal")


class PortalError(OSError):
    """The portal did not give the statement."""


def request(url, headers, timeout):
    """One GET as (status, headers, body). Every call to the portal goes through here."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as answer:
            return answer.status, dict(answer.headers), answer.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read().decode("utf-8", "replace")


def entries(base_url, bank, date, timeout):
    """The lines of one account on one day."""
    url = "%s/v2/accounts/%s/entries?%s" % (base_url, bank, urllib.parse.urlencode({"date": date}))
    status, _, body = request(url, {"Accept": "application/json"}, timeout)
    if status != 200:
        raise PortalError("portal answered %d for %s %s" % (status, bank, date))
    return json.loads(body)["entries"]
