KIND = "trail"
TITLE = "Replay set aside events (HB-2150)"
DEPENDS = ("T016", "T083")
TEXT = """
HB-2150 is on after all: build the tool to replay set aside events. What people asked of it in the thread holds, only
taking all of them in one go can wait.

`python3 -m settlement_worker.replay` lists what is set aside, one line `<event_id> <code>` each, the one received first
on top. `python3 -m settlement_worker.replay EVENT_ID` puts that one through `consumer.handle`. It gets one such run:
whatever comes of it, it then counts as replayed, and asking for it again prints `already replayed`.
"""
CHANGELOG = {"settlement-worker": "replay: list the set aside events and put one through the handler again, once"}
