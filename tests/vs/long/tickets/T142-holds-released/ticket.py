KIND = "build"
TITLE = "Holds released this month"
DEPENDS = ("T024",)
TEXT = """
For the month figures finance asks which held settlements are free again. In the worker's `holds` table a released hold
is a row whose reason starts with `released:`, followed by what the job was held for. If releasing a hold
leaves anything else in the table today, change that too.

Add `python3 -m settlement_worker.holds_report`: for every released hold one line `<job> <reason>`, with the reason
as it was before the release, without the `released:` in front, sorted by job. Holds that still stand do not belong on
it.
"""
CHANGELOG = {"settlement-worker": "holds_report: the released holds and what they were held for"}
