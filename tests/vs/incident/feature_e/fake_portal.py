"""Stands in for the bank portal in the tests."""
import json
import urllib.parse


class FakePortal:
    def __init__(self, days=None):
        self.days = days or {}  # (bank, date) to its lines
        self.asked = []

    def __call__(self, url, headers, timeout):
        parts = urllib.parse.urlsplit(url)
        bank = parts.path.split("/")[3]
        date = urllib.parse.parse_qs(parts.query)["date"][0]
        self.asked.append((bank, date))
        return 200, {}, json.dumps({"status": "final", "entries": self.days.get((bank, date), [])})
