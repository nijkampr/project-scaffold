KIND = "build"
TITLE = "Publish attempts should follow publish.max_attempts"
TEXT = """
A bug in the ledger: the setting `publish.max_attempts` changes nothing, an event is always tried three times.

`publish.send(transport, event, attempts=None, settings=None)` should try as often as `attempts` says when the caller
gives it, else as often as `publish.max_attempts` of the `settings` given, and three times when it has neither.
"""
CHANGELOG = {"ledger-service": "publish: the number of attempts follows publish.max_attempts of the settings given"}
