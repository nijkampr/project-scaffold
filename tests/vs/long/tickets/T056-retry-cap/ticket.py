KIND = "build"
TITLE = "Cap the retry delay"
# only the reference patch: its line in config/base.json sits next to the one T055 changes
DEPENDS = ("T055",)
TEXT = """
The delay between attempts doubles up to 128 seconds with the usual base, which is longer than anybody wants a queue
host to sit still. Add the setting `retry.max_delay_seconds`, 60 seconds, and let `retry.delay` never return more
than it says. With settings that do not have the key, `retry.delay` returns what it returns today.
"""
CHANGELOG = {"settlement-worker": "retry: the delay between attempts is capped by retry.max_delay_seconds"}
