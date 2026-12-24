KIND = "build"
TITLE = "Reversal reason must be one of a list"
TEXT = """
Reversals go out with whatever text the caller typed as the reason, and the reports cannot group them. `reverse.run`
accepts exactly `refund`, `chargeback` and `error`, spelled like that. Any other reason raises `ValueError` before
anything is written or published, and the service writes `reversal refused job=<job>`.
"""
CHANGELOG = {"ledger-service": "reverse: only the reasons refund, chargeback and error are accepted"}
