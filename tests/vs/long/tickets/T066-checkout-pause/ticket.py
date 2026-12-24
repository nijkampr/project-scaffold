KIND = "followup"
TITLE = "Does checkout resend without waiting too"
TEXT = """
The same question for checkout: when the provider does not answer, `provider.authorise` asks again at once. That is
the same fault, fix it there too. Give it `sleep=time.sleep` as a last argument and wait 1 second after the first
failed attempt and 2 after the second, before the next one. No pause after the last attempt.

And for the record, how is it with the ledger: as the code stands, does its publishing pause between attempts when
nobody asks it to?

Put in answers/{id}.txt:

ledger_waits: yes or no
"""
CHANGELOG = {"checkout-api": "provider: a pause between attempts"}


def expect(facts):
    return {"ledger_waits": "no"}


ANSWER = {"fields": ("ledger_waits",), "expect": expect}
